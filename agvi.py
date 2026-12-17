#!/usr/bin/env python3
# agvi.py v1 - "Antigravity Tieng Viet": dich giao dien app Google Antigravity sang tieng Viet.
# Khong sua file cua app, khong chay nen khi bat may, khong sua shortcut goc.
# Chi hoat dong khi ban mo app bang shortcut "Antigravity Tieng Viet".
#
#   python agvi.py chay          mo Antigravity + dich giao dien (tu tat khi dong app)
#   python agvi.py tao-loi-tat   tao shortcut "Antigravity Tieng Viet" ngoai Desktop
#   python agvi.py kiem-tra      kiem tra Python, duong dan app, so cau trong tu dien
import base64, json, os, socket, struct, subprocess, sys, threading, time, urllib.parse, urllib.request
from pathlib import Path

VERSION = "1"
HERE = Path(__file__).resolve().parent
DICT_FILES = [HERE / "dict" / "vi.json", HERE / "dict" / "bo-sung.json"]  # file sau ghi de file truoc
INJECTOR = HERE / "injector.js"
MISSING_FILE = HERE / "dict" / "chua-dich.txt"
LOG_FILE = HERE / "agvi.log"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ------------------------------------------------------------------ tim app
EXE_NAMES = ["Antigravity.exe", "Antigravity IDE.exe", "Antigravity - Insiders.exe"]


def notify(msg, ask=False):
    """Hop thong bao Windows (tool chay an, khong co cua so dong lenh). ask=True -> hoi Co/Khong, tra ve True neu Co."""
    log(msg)
    if os.name == "nt":
        try:
            import ctypes
            flags = 0x04 | 0x20 if ask else 0x40  # MB_YESNO|MB_ICONQUESTION hoac MB_ICONINFORMATION
            r = ctypes.windll.user32.MessageBoxW(None, msg, "Antigravity Tiếng Việt", flags | 0x10000)  # luon noi len tren
            return r == 6  # IDYES
        except Exception:
            pass
    return False


LOCK_FILE = HERE / "agvi.lock"


def agvi_already_running():
    """Ban tieng Viet dang chay roi? (doc cong tu file khoa, thu ket noi)"""
    try:
        port = int(LOCK_FILE.read_text().split()[1])
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2):
            return True
    except Exception:
        return False


def app_has_window():
    """Con cua so Antigravity nao dang hien khong? (tien trinh chay ngam thi khong co tieu de cua so)"""
    try:
        for n in EXE_NAMES:
            out = subprocess.run(["tasklist", "/V", "/FO", "CSV", "/NH", "/FI", f"IMAGENAME eq {n}"],
                                 capture_output=True, text=True, creationflags=0x08000000).stdout
            for line in out.splitlines():
                cols = [c.strip('"') for c in line.split('","')]
                if len(cols) >= 9 and cols[0].lower() == n.lower() and cols[-1] not in ("N/A", ""):
                    return True
    except Exception:
        pass
    return False


def force_close_app(timeout=15):
    for n in EXE_NAMES:
        subprocess.run(["taskkill", "/F", "/T", "/IM", n], capture_output=True, creationflags=0x08000000)
    end = time.time() + timeout
    while time.time() < end:
        if not app_running():
            return True
        time.sleep(1)
    return False


def close_app_gracefully(timeout=20):
    """Dong Antigravity nhu bam nut X (khong ep tat). Tra ve True neu da tat han."""
    for n in EXE_NAMES:
        subprocess.run(["taskkill", "/IM", n], capture_output=True, creationflags=0x08000000)
    end = time.time() + timeout
    while time.time() < end:
        if not app_running():
            return True
        time.sleep(1)
    return False


def find_app():
    env = os.environ.get("AGVI_APP")
    if env and Path(env).is_file():
        return Path(env)
    la = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    pf = [Path(os.environ.get(k, "")) for k in ("ProgramFiles", "ProgramFiles(x86)") if os.environ.get(k)]
    for name in EXE_NAMES:
        folder = name[:-4]
        for base in [la / "Programs"] + pf:
            for p in (base / folder / name, base / "Google" / folder / name):
                if p.is_file():
                    return p
    return None


def app_running():
    if os.name != "nt":
        return False
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                             creationflags=0x08000000).stdout.lower()
        return any(f'"{n.lower()}"' in out for n in EXE_NAMES)
    except Exception:
        return False


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


# ------------------------------------------------------------------ websocket toi gian (chi noi 127.0.0.1)
class WS:
    def __init__(self, url, timeout=10):
        u = urllib.parse.urlparse(url)
        if u.hostname not in ("127.0.0.1", "localhost"):
            raise ValueError("Chi cho phep ket noi trong may")
        self.sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        path = u.path + ("?" + u.query if u.query else "")
        req = (f"GET {path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("WebSocket dong khi bat tay")
            resp += chunk
        head, rest = resp.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0] + b" ":
            raise ConnectionError(head[:200].decode(errors="replace"))
        self.buf = bytearray(rest)
        self.sock.settimeout(None)
        self.lock = threading.Lock()

    def _frame(self, op, data):
        n = len(data)
        hdr = bytearray([0x80 | op])
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack(">H", n)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack(">Q", n)
        mask = os.urandom(4)
        hdr += mask
        if n:
            m = (mask * (n // 4 + 1))[:n]
            data = (int.from_bytes(data, "big") ^ int.from_bytes(m, "big")).to_bytes(n, "big")
        with self.lock:
            self.sock.sendall(bytes(hdr) + data)

    def send(self, text):
        self._frame(0x1, text.encode("utf-8"))

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("WebSocket da dong")
            self.buf += chunk
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def recv(self):
        msg = bytearray()
        while True:
            b1, b2 = self._read(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if op == 0x8:
                raise ConnectionError("WebSocket da dong")
            if op == 0x9:
                self._frame(0xA, payload)
                continue
            if op == 0xA:
                continue
            msg += payload
            if b1 & 0x80:
                return msg.decode("utf-8", "replace")

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


# ------------------------------------------------------------------ tu dien
def load_dict():
    merged = {}
    for f in DICT_FILES:
        if f.is_file():
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                merged.update({k: v for k, v in data.items() if isinstance(v, str) and not k.startswith("_")})
            except Exception as e:
                log(f"LOI doc {f.name}: {e} (bo qua file nay)")
    return merged


def dict_stamp():
    return tuple(f.stat().st_mtime if f.is_file() else 0 for f in DICT_FILES)


# chi dich trong cua so cua Antigravity (giong cach repo goc nhan dien)
DETECT = ("Boolean(window.location && (window.location.protocol === 'vscode-file:' || "
          "/^https?:\\/\\/(?:127\\.0\\.0\\.1|localhost):\\d+\\//i.test(window.location.href || '')) || "
          "window.electronNative || document.querySelector('[id=\"antigravity.agentSidePanelInputBox\"], "
          "body[data-agy-theme], body[data-newux-theme]'))")


class Session(threading.Thread):
    def __init__(self, target, boot_src):
        super().__init__(daemon=True)
        self.tid = target["id"]
        self.url = target.get("url", "")
        self.ws = WS(target["webSocketDebuggerUrl"])
        self.pending, self.next_id, self.alive = {}, 0, True
        self.idlock = threading.Lock()
        self.script_id = None
        self.start()
        self.active = self.setup(boot_src)

    def run(self):
        try:
            while True:
                msg = json.loads(self.ws.recv())
                if "id" in msg and msg["id"] in self.pending:
                    slot = self.pending[msg["id"]]
                    slot[1] = msg
                    slot[0].set()
        except Exception:
            pass
        self.alive = False
        for slot in list(self.pending.values()):
            slot[0].set()

    def call(self, method, params=None, timeout=15):
        with self.idlock:
            self.next_id += 1
            i = self.next_id
            slot = [threading.Event(), None]
            self.pending[i] = slot
        self.ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        slot[0].wait(timeout)
        self.pending.pop(i, None)
        res = slot[1]
        if res is None:
            raise TimeoutError(method)
        if "error" in res:
            raise RuntimeError(f"{method}: {res['error'].get('message')}")
        return res.get("result", {})

    def evaluate(self, expr, timeout=15):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True}, timeout)
        return (r.get("result") or {}).get("value")

    def setup(self, boot_src):
        try:
            if not self.evaluate(DETECT, 8):
                return False
        except Exception:
            return False
        try:
            self.call("Page.enable", timeout=5)
            self.script_id = self.call("Page.addScriptToEvaluateOnNewDocument", {"source": boot_src}).get("identifier")
        except Exception:
            pass  # mot so loai cua so khong ho tro, van dich truc tiep duoc
        self.evaluate(boot_src, 30)
        return True

    def update(self, boot_src, dict_json):
        try:
            if self.script_id:
                self.call("Page.removeScriptToEvaluateOnNewDocument", {"identifier": self.script_id}, 5)
                self.script_id = self.call("Page.addScriptToEvaluateOnNewDocument", {"source": boot_src}).get("identifier")
        except Exception:
            pass
        self.evaluate(f"window.__AGVI__ && window.__AGVI__.setDict({dict_json})", 30)

    def take_missing(self):
        v = self.evaluate("window.__AGVI__ ? window.__AGVI__.takeMissing() : []", 10)
        return v if isinstance(v, list) else []


def get_targets(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=3) as r:
        return json.loads(r.read().decode("utf-8"))


def make_boot():
    d = load_dict()
    dj = json.dumps(d, ensure_ascii=False)
    return f"window.__AGVI_DICT__ = {dj};\n" + INJECTOR.read_text(encoding="utf-8"), dj, len(d)


def save_missing(items):
    old = set()
    if MISSING_FILE.is_file():
        old = set(MISSING_FILE.read_text(encoding="utf-8").splitlines())
    known = load_dict()
    new = [s for s in dict.fromkeys(items) if s and s not in old and s not in known and "\n" not in s]
    if new:
        with open(MISSING_FILE, "a", encoding="utf-8") as f:
            f.write("\n".join(new) + "\n")
        log(f"Ghi them {len(new)} cau chua dich vao dict/chua-dich.txt")


# ------------------------------------------------------------------ lenh: chay
def cmd_chay():
    app = find_app()
    if not app:
        notify("Không tìm thấy Antigravity.\nĐặt biến môi trường AGVI_APP = đường dẫn Antigravity.exe rồi chạy lại.")
        return 1
    if agvi_already_running():
        notify("Antigravity Tiếng Việt đang chạy rồi.\nHãy chuyển sang cửa sổ Antigravity đang mở.")
        return 0
    if app_running():
        ok = notify("Antigravity đang mở (bản tiếng Anh).\n\nTắt nó và mở lại bằng tiếng Việt?\n"
                    "Nhớ lưu công việc đang dở trước khi bấm Có.", ask=True)
        if not ok:
            return 0
        if not close_app_gracefully():
            if app_has_window():
                notify("Cửa sổ Antigravity chưa đóng (có thể đang hỏi lưu file).\n"
                       "Hãy tự đóng cửa sổ đó rồi bấm lại shortcut.")
                return 1
            ok = notify("Antigravity đã đóng cửa sổ nhưng vẫn còn chạy ngầm.\n\n"
                        "Buộc tắt phần chạy ngầm để mở bản tiếng Việt?", ask=True)
            if not ok or not force_close_app():
                notify("Chưa tắt được Antigravity. Mở Task Manager, tab Details, "
                       "kết thúc các tiến trình Antigravity.exe rồi bấm lại shortcut.")
                return 1
        time.sleep(1)
    port = free_port()
    try:
        LOCK_FILE.write_text(f"{os.getpid()} {port}")
    except Exception:
        pass
    boot, dj, n = make_boot()
    log(f"Mo {app.name} (cong go loi {port}, chi trong may), tu dien {n} cau")
    flags = 0x00000008 | 0x00000200 if os.name == "nt" else 0  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    subprocess.Popen([str(app), f"--remote-debugging-port={port}"],
                     cwd=str(app.parent), creationflags=flags, close_fds=True)

    sessions, failed_until, stamp = {}, {}, dict_stamp()
    last_missing, misses, started = time.time(), 0, time.time()
    while True:
        time.sleep(2)
        try:
            targets = get_targets(port)
            misses = 0
        except Exception:
            misses += 1
            if time.time() - started < 40:
                continue
            if misses >= 3:
                log("Antigravity da dong -> tat che do tieng Viet.")
                try:
                    LOCK_FILE.unlink()
                except Exception:
                    pass
                return 0
            continue
        # tu dien thay doi (vd agy vua dich them) -> nap lai ngay
        if dict_stamp() != stamp:
            stamp = dict_stamp()
            boot, dj, n = make_boot()
            log(f"Nap lai tu dien: {n} cau")
            for s in list(sessions.values()):
                if s.alive and s.active:
                    try:
                        s.update(boot, dj)
                    except Exception as e:
                        log(f"Loi cap nhat cua so: {e}")
        live = set()
        for t in targets:
            if t.get("type") not in ("page", "iframe", "webview") or not t.get("webSocketDebuggerUrl"):
                continue
            url = t.get("url", "")
            if url.startswith(("devtools://", "chrome-extension://", "chrome://")):
                continue
            key = (t["id"], url)
            live.add(key)
            s = sessions.get(key)
            if s and s.alive:
                continue
            if failed_until.get(key, 0) > time.time():
                continue
            try:
                s = Session(t, boot)
                sessions[key] = s
                if s.active:
                    log(f"Da dich: {url[:90]}")
                else:
                    s.ws.close()
                    failed_until[key] = time.time() + 30
            except Exception as e:
                failed_until[key] = time.time() + 15
                log(f"Chua gan duoc vao {url[:60]}: {e}")
        for key in [k for k in sessions if k not in live or not sessions[k].alive]:
            sessions.pop(key).ws.close()
        if time.time() - last_missing > 30:
            last_missing = time.time()
            items = []
            for s in sessions.values():
                if s.alive and s.active:
                    try:
                        items += s.take_missing()
                    except Exception:
                        pass
            if items:
                save_missing(items)


# ------------------------------------------------------------------ lenh: tao-loi-tat, kiem-tra
def cmd_tao_loi_tat():
    if os.name != "nt":
        print("Chi dung tren Windows.")
        return 1
    app = find_app()
    # chay bang pythonw (khong hien cua so dong lenh); khong co thi moi dung khoi-dong.cmd
    pyw = Path(sys.executable).with_name("pythonw.exe")
    if pyw.is_file():
        launcher, args = pyw, f'"{HERE / "agvi.py"}" chay'
    else:
        launcher, args = HERE / "khoi-dong.cmd", ""
    icon = f"{app},0" if app else ""
    ps = f"""
$ws = New-Object -ComObject WScript.Shell
$desk = [Environment]::GetFolderPath('Desktop')
$tmp = Join-Path $desk 'Antigravity Tieng Viet.lnk'   # WScript khong nhan chu co dau -> tao ten khong dau truoc
$final = Join-Path $desk ('Antigravity Ti' + [char]0x1EBF + 'ng Vi' + [char]0x1EC7 + 't.lnk')
if (Test-Path -LiteralPath $final) {{ Remove-Item -LiteralPath $final -Force }}
$s = $ws.CreateShortcut($tmp)
$s.TargetPath = '{str(launcher).replace("'", "''")}'
$s.Arguments = '{args.replace("'", "''")}'
$s.WorkingDirectory = '{str(HERE).replace("'", "''")}'
$s.WindowStyle = 7
$s.Description = 'Mo Antigravity voi giao dien tieng Viet'
if ('{icon}') {{ $s.IconLocation = '{icon.replace("'", "''")}' }}
$s.Save()
Move-Item -LiteralPath $tmp -Destination $final -Force
"""
    enc = base64.b64encode(ps.encode("utf-16-le")).decode()
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc])
    print("Da tao shortcut 'Antigravity Tieng Viet' ngoai Desktop." if r.returncode == 0 else "Tao shortcut loi.")
    return r.returncode


def cmd_kiem_tra():
    print(f"agvi.py v{VERSION} | Python {sys.version.split()[0]}")
    app = find_app()
    print(f"Antigravity: {app or 'KHONG TIM THAY (dat AGVI_APP)'}")
    print(f"Dang mo: {'co' if app_running() else 'khong'}")
    for f in DICT_FILES:
        if f.is_file():
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
                same = sum(1 for k, v in d.items() if k == v)
                print(f"{f.name}: {len(d)} cau ({same} cau con giong tieng Anh)")
            except Exception as e:
                print(f"{f.name}: LOI JSON - {e}")
        else:
            print(f"{f.name}: chua co")
    print(f"injector.js: {'co' if INJECTOR.is_file() else 'THIEU'}")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "chay"
    fn = {"chay": cmd_chay, "tao-loi-tat": cmd_tao_loi_tat, "kiem-tra": cmd_kiem_tra}.get(cmd)
    if not fn:
        print(__doc__ or "Lenh: chay | tao-loi-tat | kiem-tra")
        sys.exit(2)
    sys.exit(fn() or 0)
