# 模擬遊戲裡 CardText 的逐行翻譯（CardText.cs TranslateCore），檢查對戰提示在遊戲裡實際會不會中文：
#   ・多行提示「部分行翻到、部分沒翻到」→ Post 加了 <align=left>，XUnity 不再處理，剩下的行會留英文
#   ・含 Auto:/ENCORE 等會被 EnrichenText 換掉的字，但整段都沒翻到 → XUnity 整段對不到，整句英文
# check_update.py 的「對戰提示：沒翻譯 0 句」只代表 CardPrompts.txt 有整段譯文，不代表遊戲裡用得到。
# 用法：python check_prompt_lines.py [列出幾筆]
import json, glob, os, re, sys
D = os.path.dirname(os.path.abspath(__file__))
SIM = r'C:\Users\Gary\Desktop\WS模擬器'
PROMPTS = os.path.join(os.path.dirname(D), 'files', 'AutoTranslator', 'Translation', 'tw', 'Text', 'CardPrompts.txt')

m = {}
for f in glob.glob(os.path.join(SIM, 'AutoTranslator', 'Translation', 'tw', 'CardText', '*.json')):
    for k, v in json.load(open(f, encoding='utf-8')).items():
        m.setdefault(k, v)
DMG = re.compile(r'^\((\d+) Damage\)$')
TRIG = re.compile(r'\b(?:Auto|Cont|Act):|CxCombo|REPLAY|BOND/|\b(?:ENCORE|BRAINSTORM|ALARM|SHIFT|BACKUP|ACCELERATE|ASSIST|EXPERIENCE|MEMORY|RECOLLECTION|CHANGE)\b')


def line_ok(line):
    if line in m or line.rstrip() in m: return True
    tr = line.strip()
    if tr == '': return None
    if tr != line and tr in m: return True
    if len(tr) > 2 and tr[0] == '"' and tr[-1] == '"' and tr[1:-1].strip() in m: return True
    dot = tr.find('. ')
    if 0 < dot <= 2 and tr[0].isdigit() and (tr[dot + 2:].strip() in m or tr[dot + 2:].strip() + '.' in m): return True
    if DMG.match(tr): return True
    p = 0
    while p < len(line) and line[p] == '<':
        e = line.find('>', p)
        if e < 0: break
        p = e + 1
        if line[p:] in m or line[p:].rstrip() in m: return True
    return False


def main(show=15):
    seen = []
    for line in open(PROMPTS, encoding='utf-8-sig'):
        line = line.rstrip('\r\n')
        if not line or line.startswith('//'): continue
        mm = re.search(r'(?<!\\)=', line)
        if not mm: continue
        en = line[:mm.start()].replace('\\=', '=')
        if '«' not in en and en not in seen: seen.append(en)
    partial, none = [], []
    for en in seen:
        res = [line_ok(l) for l in en.split('\\n')]
        got = [r for r in res if r is not None]
        if len(res) > 1 and any(got) and not all(got):
            partial.append((en, [l for l, r in zip(en.split('\\n'), res) if r is False]))
        elif TRIG.search(en) and not any(got):
            none.append(en)
    print('對戰提示逐行模擬：多行提示 %d 句，翻一半 %d 句；含圖示關鍵字但整句沒翻 %d 句'
          % (sum(1 for e in seen if '\\n' in e), len(partial), len(none)))
    for en, miss in partial[:show]:
        print('  [翻一半] ' + en[:120])
        for l in miss: print('      缺：' + l[:120])
    for en in none[:show]:
        print('  [整句英文] ' + en[:140])
    print('  （腳本把換行打成「/n」的那 1 句是卡片腳本本身的錯字，可以忽略）')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
