"""Prepare a short native-face capture session; --restore undoes only our settings."""
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
CACHE = ROOT / '.cache/LumineDeniaRed/face-animation'
GIMI = pathlib.Path('E:/GIMI')
LAUNCHER = pathlib.Path.home() / 'AppData/Roaming/XXMI Launcher/XXMI Launcher Config.json'
STATE = CACHE / 'capture-settings.json'
DEST = GIMI / 'Mods/LumineDeniaRedCapture'
CHANGES = {'hunting': '2', 'analyse_options': 'mono', 'dump_usage': '1'}


def setting(text, key):
    matches = re.findall(r'^' + re.escape(key) + r'\s*=\s*([^\r\n]*)', text, re.M)
    assert len(matches) == 1, (key, len(matches))
    return matches[0].strip()


def change(text, key, value):
    result, count = re.subn(r'^(' + re.escape(key) + r'\s*=\s*)[^\r\n]*',
                            lambda m: m[1] + value, text, flags=re.M)
    assert count == 1, (key, count)
    return result


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    ini = GIMI / 'd3dx.ini'
    text = ini.read_bytes().decode('utf-8-sig')
    config = json.loads(LAUNCHER.read_text(encoding='utf-8-sig'))
    migoto = config['Importers']['GIMI']['Migoto']
    if '--restore' in sys.argv:
        saved = json.loads(STATE.read_text(encoding='utf-8'))
        assert saved['active'], 'Capture settings already restored'
        for key, desired in CHANGES.items():
            assert setting(text, key) == desired, 'Setting changed externally: ' + key
            text = change(text, key, saved['ini'][key])
        assert migoto['enable_hunting'] is True, 'Launcher hunting setting changed externally'
        migoto['enable_hunting'] = saved['enable_hunting']
        helper = DEST / 'NativeFaceCapture.ini'
        assert helper.read_bytes() == pathlib.Path(__file__).with_name(helper.name).read_bytes()
        helper.unlink()
        if not any(DEST.iterdir()):
            DEST.rmdir()
        saved['active'] = False
    else:
        assert not STATE.exists() or not json.loads(STATE.read_text())['active'], 'Already prepared'
        assert not DEST.exists(), 'Capture destination already exists'
        saved = {'active': True, 'ini': {k: setting(text, k) for k in CHANGES},
                 'enable_hunting': migoto['enable_hunting']}
        STATE.write_text(json.dumps(saved, indent=2), encoding='utf-8')
        for key, value in CHANGES.items():
            text = change(text, key, value)
        migoto['enable_hunting'] = True
        DEST.mkdir()
        shutil.copyfile(pathlib.Path(__file__).with_name('NativeFaceCapture.ini'), DEST / 'NativeFaceCapture.ini')
    ini.write_bytes(text.encode('utf-8'))
    LAUNCHER.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')
    STATE.write_text(json.dumps(saved, indent=2), encoding='utf-8')
    assert {k: setting(ini.read_text(encoding='utf-8'), k) for k in CHANGES} == (
        CHANGES if saved['active'] else saved['ini'])
    assert json.loads(LAUNCHER.read_text(encoding='utf-8'))['Importers']['GIMI']['Migoto']['enable_hunting'] == migoto['enable_hunting']
    print('Capture prepared: NumPad 0 once, F8 neutral, then F8 during speech.' if saved['active'] else 'Capture settings restored.')


if __name__ == '__main__':
    main()
