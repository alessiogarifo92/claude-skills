"""The three devices used by the tests and the demo."""
import copy, json, os, pathlib, time

def when(days): return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - days * 86400))

GB = 1024 * 1024
WORLD = {"online": [], "devices": {
    "192.168.1.95:41000": {"ip": "192.168.1.95", "paired": False, "pair_port": 37001, "code": "482913", "model": "MiTV-MZTU0", "android": "14",
        "mem": [1.8 * GB // 1, 190000], "disk": [4 * GB, 400000], "cache": 660000, "up": 12, "battery": "  present: false\n  level: 0\n  temperature: 0", "anim": "1.0",
        "apps": ["com.crunchyroll.crunchyroid", "it.rainet.androidtv", "com.disney.disneyplus"], "off": [],
        "used": [["com.crunchyroll.crunchyroid", when(140)], ["it.rainet.androidtv", when(1.2)], ["com.disney.disneyplus", "1970-01-01 01:00:00"]]},
    "192.168.1.21:42000": {"ip": "192.168.1.21", "paired": True, "code": "000000", "model": "SM-X230", "android": "16",
        "mem": [5.7 * GB // 1, 2700000], "disk": [103 * GB, 77 * GB], "cache": 4 * GB, "up": 2, "battery": "  present: true\n  level: 81\n  temperature: 290", "anim": "0.5",
        "apps": ["org.videolan.vlc", "com.ing.mobile", "com.duolingo"], "off": ["com.duolingo"], "stubborn": ["org.videolan.vlc"],
        "used": [["org.videolan.vlc", when(95)], ["com.ing.mobile", when(3)]]},
}}

def write(path):
    w = copy.deepcopy(WORLD)
    for d in w["devices"].values(): d["mem"] = [int(x) for x in d["mem"]]
    pathlib.Path(path).write_text(json.dumps(w))

def install(folder):
    """Point PATH, CASA_DATA and FAKE_ADB at a throwaway folder."""
    folder = pathlib.Path(folder); (folder / "bin").mkdir()
    (folder / "bin" / "adb").symlink_to(pathlib.Path(__file__).resolve().parent / "fake_adb")
    write(folder / "adb.json")
    os.environ.update(PATH=f"{folder / 'bin'}:{os.environ['PATH']}", CASA_DATA=str(folder / "data"), FAKE_ADB=str(folder / "adb.json"))
