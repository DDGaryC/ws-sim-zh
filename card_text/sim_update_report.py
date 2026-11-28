# 模擬器更新後的總檢查報告（給 /ws-check 用）：
#   1. 版本號與更新說明（Weiss Schwarz_Data\level0 裡的 changelog 第一段）
#   2. 遊戲程式有沒有換：比較最新兩個 Assembly-CSharp.dll.<日期>.bak（ReiPatcher 打補丁前的原檔），
#      有換就用 ilspycmd 反編譯（快取在 card_text\_decomp\），列出新增的字串常數 → 找新的介面文字
#   3. WSZH.* 補丁標籤是不是都還在 Assembly-CSharp.dll 裡（少了代表補丁失效，要改 LangPatch.cs 等）
#   4. CardText_dump.tsv 是不是在卡片更新／程式更新之後才輸出的（不是的話要請使用者按 Ctrl+Shift+F12）
#   5. 場景資料（level*、resources.assets）裡新出現、還沒翻譯的介面文字（和上次記錄的比）
# 用法：python sim_update_report.py
import os, re, glob, subprocess, datetime, json
D = os.path.dirname(os.path.abspath(__file__))
SIM = r'C:\Users\Gary\Desktop\WS模擬器'
DATA = os.path.join(SIM, 'Weiss Schwarz_Data')
MANAGED = os.path.join(DATA, 'Managed')
TEXT = os.path.join(os.path.dirname(D), 'files', 'AutoTranslator', 'Translation', 'tw', 'Text')
DECOMP = os.path.join(D, '_decomp')
SEEN = os.path.join(D, 'prefab_strings_seen.txt')
TAGS = ['WSZH.Lang', 'WSZH.CardText', 'WSZH.CardAlign', 'WSZH.CardSearch', 'WSZH.JpArt', 'WSZH.ReplayFix', 'WSZH.ReplayFix2',
        'WSZH.NameSearch', 'WSZH.SeriesSearch', 'WSZH.RemotePrompt', 'WSZH.AiInspector', 'WSZH.MainMenuMusic', 'WSZH.AiFix']


def section(t): print('\n==== ' + t + ' ====')


def version():
    d = open(os.path.join(DATA, 'level0'), 'rb').read()
    i = d.find(b'<b><u>VERSION ')
    if i < 0: return None, ''
    j = d.find(b'<b><u>VERSION ', i + 10)
    block = d[i:j if j > 0 else i + 3000].decode('utf-8', 'replace')
    v = re.search(r'VERSION ([0-9.]+)', block).group(1)
    return v, re.sub(r'</?[bu]>', '', block).strip()


def cs_strings(line):
    # 一行 C# 裡的字串常數（處理跳脫字元與字元常數，不會把兩個字串中間的程式碼抓進來）
    out, i, n = [], 0, len(line)
    while i < n:
        c = line[i]
        if c == '/' and line[i:i + 2] == '//': break
        if c == "'":
            j = i + 1
            while j < n and line[j] != "'":
                j += 2 if line[j] == '\\' else 1
            i = j + 1; continue
        if c == '"':
            j, buf = i + 1, ''
            while j < n and line[j] != '"':
                if line[j] == '\\' and j + 1 < n: buf += line[j:j + 2]; j += 2
                else: buf += line[j]; j += 1
            if len(buf) >= 3: out.append(buf)
            i = j + 1; continue
        i += 1
    return out


def strings_of(bak):
    out = os.path.join(DECOMP, os.path.basename(bak))
    cache = out + '.strings.json'
    if os.path.exists(cache): return set(json.load(open(cache, encoding='utf-8')))
    os.makedirs(out, exist_ok=True)
    subprocess.run(['ilspycmd', '-p', '-o', out, '-r', MANAGED, bak], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    s = set()
    for f in glob.glob(os.path.join(out, '*.cs')):
        for line in open(f, encoding='utf-8', errors='ignore'):
            s.update(cs_strings(line))
    json.dump(sorted(s), open(cache, 'w', encoding='utf-8'), ensure_ascii=False)
    return s


def translation_keys():
    keys = set()
    for f in glob.glob(os.path.join(TEXT, '*.txt')):
        for l in open(f, encoding='utf-8-sig', errors='ignore'):
            if '=' in l and not l.startswith('//'):
                keys.add(l.split('=', 1)[0].replace('\\n', '\n').replace('\\=', '=').strip())
    return keys


def main():
    v, notes = version()
    section('1. 模擬器版本')
    print('目前版本：' + str(v))
    print(notes[:2500])

    section('2. 遊戲程式（Assembly-CSharp）')
    baks = sorted(glob.glob(os.path.join(MANAGED, 'Assembly-CSharp.dll.*.bak')))
    cur = os.path.join(MANAGED, 'Assembly-CSharp.dll')
    print('目前的 dll：%s' % datetime.datetime.fromtimestamp(os.path.getmtime(cur)).strftime('%Y-%m-%d %H:%M'))
    for b in baks[-3:]:
        print('  原檔備份 %s（原檔時間 %s）' % (os.path.basename(b), datetime.datetime.fromtimestamp(os.path.getmtime(b)).strftime('%Y-%m-%d %H:%M')))
    if len(baks) >= 2:
        new, old = strings_of(baks[-1]), strings_of(baks[-2])
        added = sorted(x for x in new - old if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', x))
        keys = translation_keys()
        print('最新兩個原檔的差異：新增字串 %d 個（已扣掉純識別字）；其中還沒有翻譯的：' % len(added))
        for x in added:
            if x.strip() not in keys: print('  ' + x[:160])
        print('（[ContPerfCapture]、GameLogStatsParser、Debug 這類開發用訊息不用翻；玩家看得到的才翻）')

    section('3. 補丁標籤')
    dll = open(cur, 'rb').read()
    missing = [t for t in TAGS if t.encode() not in dll]
    print('全部都在' if not missing else '少了：' + '、'.join(missing) + '（補丁失效，要查 LangPatch.cs／對應的 Patch）')

    section('4. 卡片文字輸出（CardText_dump.tsv）')
    dump = os.path.join(SIM, 'CardText_dump.tsv')
    lu = os.path.join(SIM, 'CardContent', 'last_card_update.txt')
    dt = os.path.getmtime(dump) if os.path.exists(dump) else 0
    need = []
    if os.path.exists(lu):
        s = open(lu, encoding='utf-8-sig').read().strip()[:19]
        try:
            t = datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp()
            print('上次更新卡片：%s（UTC）' % s)
            if dt < t: need.append('卡片資料更新之後')
        except ValueError: pass
    if dt < os.path.getmtime(cur): need.append('遊戲程式更新之後')
    print('輸出時間：%s' % (datetime.datetime.fromtimestamp(dt).strftime('%Y-%m-%d %H:%M') if dt else '沒有'))
    print('OK，是最新的' if not need else '★ 要重新輸出（' + '、'.join(need) + '還沒輸出）：請使用者開遊戲，在主選單按 Ctrl+Shift+F12，等畫面上方顯示完成')

    section('5. 場景資料裡新的介面文字（候選，和上次記錄比）')
    keys = translation_keys()
    cands = set()
    for f in glob.glob(os.path.join(DATA, 'level*')) + [os.path.join(DATA, 'resources.assets')]:
        if f.endswith('.resS') or not os.path.isfile(f): continue
        d = open(f, 'rb').read()
        for mm in re.finditer(rb'([\x04-\x60])\x00\x00\x00([ -~\n]{4,96})', d):
            n = mm.group(1)[0]; s = mm.group(2)[:n]
            if len(s) != n: continue
            t = s.decode().strip()
            if ' ' not in t or not re.search(r'[a-z]{2}', t) or not t[:1].isalpha(): continue
            if t in keys or re.fullmatch(r'Text \(TMP\).*|.*\(\d+\)|[A-Za-z]+ [A-Za-z]+ \d+', t): continue
            cands.add(t)
    seen = set(l.rstrip('\n') for l in open(SEEN, encoding='utf-8')) if os.path.exists(SEEN) else None
    new = sorted(cands - seen) if seen is not None else []
    with open(SEEN, 'w', encoding='utf-8', newline='\n') as f:
        for t in sorted(cands | (seen or set())): f.write(t.replace('\n', ' ') + '\n')
    if seen is None: print('第一次執行，記錄了 %d 個候選當作基準（下次只列新出現的）' % len(cands))
    else:
        print('新出現 %d 個：' % len(new))
        for t in new: print('  ' + t.replace('\n', '\\n')[:120])


if __name__ == '__main__':
    main()
