# DDR3L 1 個構成 (U301 のみ、A/C は 33Ω の直列抵抗つき) の配線長を AN5122 の規則で確かめる (2026-11-30)
#   ddr_check.py (2 個構成用) の 1 個版。違い:
#     - アドレス・コマンド (A/C) は直列抵抗でネットが分かれている (SoC 側 DDR_xxx、DDR 側 DDR_xxx_M)。
#       全長 = (U1 のパッド → 抵抗のパッド: DDR_xxx) + (抵抗のパッド間の距離) + (抵抗のパッド → U301 のパッド: DDR_xxx_M)
#     - メモリは U301 だけ。データはバイト 0・1 だけ (バイト 2・3 は未接続)。
#   ビアの長さは層の間の厚み (ddr_graph.py)。IC パッケージの中の長さは入れていない (ST の表が必要)。
#   規則 (AN5122 Rev 3、6.2 / 6.3 節):
#     - 同じバイトの DQ・DQM と DQS (P/N の平均) の差 ±1.016mm
#     - DQS は CLK (平均) より 0〜14.986mm 短い
#     - A/C は CLK より 0〜1.016mm 短い。CLK は最大 120mm
#   ペアの P/N の差も出す (許容値は AN5122 に無い)。
# usage: python ddr_total.py [pcb] [--tol T] [--strict] [--json out.json] [--all]
#   既定は 2mm の許容 (ユーザーの判断、2026-11-30): DQ-DQS は ±2mm、CLK-A/C は 0〜+2mm (A/C は CLK より 0〜2mm 短い、AN5122 の向きを守る)。P/N の差は 10mm 以内。CLK-DQS は常に AN5122 の 0〜14.986mm。
#   --tol T : 許容を T (mm) に変える (CLK-A/C は 0〜+T、DQ-DQS は ±T)
#   --strict: AN5122 の値そのまま (DQ-DQS ±1.016mm、CLK-A/C 0〜1.016mm)
#   --all   : A/C の全部の行を出す (なければ外れだけ)
import sys, re, json, os
import pcbnew

args = [a for a in sys.argv[1:] if not a.startswith('--')]
PCB = args[0] if args and not args[0].replace('.', '').isdigit() and not args[0].endswith('.json') else 'C:/MyWorks/ACROSS_V3_STM32/kicad/ACROSS_V3.kicad_pcb'
OUT = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
TOL = float(sys.argv[sys.argv.index('--tol') + 1]) if '--tol' in sys.argv else (None if '--strict' in sys.argv else 2.0)
SHOW_ALL = '--all' in sys.argv
PN_MAX = 10.0
MEM = 'U301'
SOC = 'U1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ddr_graph

b = pcbnew.LoadBoard(PCB)
graph, pads = ddr_graph.build(b)
T = pcbnew.ToMM


def dist(net, src, dst):
    # src から dst (節点) までの最短の長さ。つながっていなければ None
    if net not in graph or src not in graph[net] or dst not in graph[net]:
        return None
    return ddr_graph.dist(graph, net, src).get(dst)


def f(v):
    return '  --  ' if v is None else f'{v:6.1f}'


def mean(a, c):
    return None if a is None or c is None else (a + c) / 2


def direct(net):
    # 直結のネット (CLK・データ): U1 のパッド → U301 のパッド
    if (net, SOC) not in pads or (net, MEM) not in pads:
        return None
    return dist(net, pads[(net, SOC)], pads[(net, MEM)])


bad = []
unrouted = []
# ---- CLK ----
clkp, clkn = direct('DDR_CLKP'), direct('DDR_CLKN')
clk = mean(clkp, clkn)
print(f'CLK  {MEM} {f(clk)}   P/N の差 {f(abs(clkp - clkn) if clkp is not None and clkn is not None else None)}')
if clk is None:
    unrouted.append('CLK')
elif clk > 120:
    bad.append(f'CLK {clk:.1f} > 120')
if TOL and clkp is not None and clkn is not None and abs(clkp - clkn) > PN_MAX:
    bad.append('CLK P/N差')

# ---- データ (バイト 0・1) ----
lane_len = {}
lanes = {}
for k in (0, 1):
    dqs_p, dqs_n = direct(f'DDR_DQS{k}P'), direct(f'DDR_DQS{k}N')
    dqs = mean(dqs_p, dqs_n)
    lane_len[k] = dqs
    pn = abs(dqs_p - dqs_n) if dqs is not None else None
    mem = [f'DDR_DQ{i}' for i in range(8 * k, 8 * k + 8)] + [f'DDR_DQM{k}']
    dv = {}
    for m in mem:
        v = direct(m)
        dv[m] = None if v is None or dqs is None else v - dqs
    nbad = sum(1 for v in dv.values() if v is None or abs(v) > (TOL or 1.016))
    c2 = None if dqs is None or clk is None else clk - dqs
    lanes[k] = (dqs, dv, pn, c2, dqs_p, dqs_n)
    print(f'レーン{k} DQS {f(dqs)} P/N差 {f(pn)}  CLK-DQS {f(c2)} (0〜15)  DQ-DQS の差: ' + ' '.join(f'{m[4:]}{"" if v is None else f"{v:+.1f}"}' for m, v in dv.items()) + f'  外れ {nbad}')
    if dqs is None:
        unrouted.append(f'レーン{k} DQS')
    if nbad:
        bad.append(f'レーン{k} DQ-DQS 外れ・未配線 {nbad}')
    if TOL and pn is not None and pn > PN_MAX:
        bad.append(f'レーン{k} DQS P/N差 {pn:.1f}')
    if c2 is None or not (0 <= c2 <= 14.986):
        bad.append(f'レーン{k} CLK-DQS {c2}')
if None not in lane_len.values():
    print(f'バイト 1 - バイト 0 の長さの差: {lane_len[1] - lane_len[0]:+.1f}')

# ---- A/C (直列抵抗をまたいだ合計) ----
AC = [f'DDR_A{i}' for i in range(16)] + ['DDR_BA0', 'DDR_BA1', 'DDR_BA2', 'DDR_RASN', 'DDR_CASN', 'DDR_WEN', 'DDR_CSN', 'DDR_CKE', 'DDR_ODT']
# ネット -> 直列抵抗の部品番号 (DDR_xxx と DDR_xxx_M の両方にパッドを持つ部品)
ser = {}
for fp in b.GetFootprints():
    ns = {pd.GetNetname(): pd for pd in fp.Pads()}
    for n in AC:
        if n in ns and n + '_M' in ns:
            ser[n] = (fp.GetReference(), ns[n], ns[n + '_M'])
rows = []
for n in AC:
    if n not in ser:
        rows.append((n, None, None, None, None, None))
        bad.append(f'{n}: 直列抵抗が見つからない')
        continue
    ref, p_soc, p_mem = ser[n]
    a = dist(n, pads[(n, SOC)], pads[(n, ref)]) if (n, SOC) in pads and (n, ref) in pads else None
    c = dist(n + '_M', pads[(n + '_M', ref)], pads[(n + '_M', MEM)]) if (n + '_M', MEM) in pads and (n + '_M', ref) in pads else None
    rl = T((p_soc.GetPosition() - p_mem.GetPosition()).EuclideanNorm())
    tot = None if a is None or c is None else a + rl + c
    rows.append((n, ref, a, rl, c, tot))
nb = 0
rng = []
prev_grp = None
for idx, (n, ref, a, rl, c, tot) in enumerate(rows):
    d = None if tot is None or clk is None else clk - tot
    if d is not None:
        rng.append(d)
    ok = d is not None and (0 <= d <= (TOL if TOL else 1.016))
    if not ok:
        nb += 1
    if (SHOW_ALL or not ok) and prev_grp is not None and idx // 5 != prev_grp:
        print("  " + "-" * 100)  # 5 本ごとに横線
    if SHOW_ALL or not ok:
        prev_grp = idx // 5
        print(f'  A/C {n[4:]:5s} {ref or "--":5s} SoC側 {f(a)} + R {rl if rl is not None else 0:4.1f} + DDR側 {f(c)} = 全長 {f(tot)}  CLK-A/C {"  --  " if d is None else f"{d:+6.2f}"} {"OK" if ok else "外れ"}')
print(f'A/C: CLK-A/C の範囲 {min(rng) if rng else 0:+.2f} 〜 {max(rng) if rng else 0:+.2f} (0〜{TOL if TOL else 1.016})  外れ・未配線 {nb}/{len(AC)}')
if nb:
    bad.append(f'A/C 外れ・未配線 {nb}')
print('規則の外れ・未配線:', len(bad), '; '.join(bad))

# ---- やること一覧 (どの配線を何 mm 伸ばす・縮めるか) ----
W = TOL if TOL else 1.016
todo = []
if clk is None:
    todo.append('CLK: 未配線')
elif clk > 120:
    todo.append(f'CLK を {clk - 120:.1f}mm 以上縮める (120mm 以下)')
if clkp is not None and clkn is not None and TOL and abs(clkp - clkn) > PN_MAX:
    todo.append(f'CLK の P/N の差 {abs(clkp - clkn):.1f}mm: 短い方を伸ばす')
for k in (0, 1):
    dqs, dv, pn, c2, dqs_p, dqs_n = lanes[k]
    if dqs is None:
        todo.append(f'DQS{k}: 未配線')
        continue
    lo, hi = (None, None) if clk is None else (clk - 14.986, clk)
    todo.append(f'DQS{k}: 今 P {dqs_p:.1f} / N {dqs_n:.1f} (平均 {dqs:.1f}mm)。目標は平均 {"--" if lo is None else f"{lo:.1f}〜{hi:.1f}"}mm (CLK-14.986 〜 CLK)')
    new_mean = dqs
    # (1) P と N の長さをそろえる (AN5122 に値はないが、差が大きいと差動ペアとして悪い。0.5mm 超なら短い方を伸ばす)
    if pn is not None and pn > 0.5:
        short = 'P' if dqs_p < dqs_n else 'N'
        todo.append(f'  → DQS{k}{short} を {pn:.1f}mm 伸ばして P/N をそろえる (今 P-N の差 {pn:.1f}mm)')
        new_mean = max(dqs_p, dqs_n)
    # (2) CLK との差 (DQS は CLK より 0〜14.986mm 短い) を範囲に入れる
    if lo is not None:
        if new_mean < lo:
            todo.append(f'  → DQS{k} の P・N とも {lo - new_mean:.1f}mm 以上伸ばす (CLK-DQS {clk - new_mean:.1f} → 14.986 以内)')
            new_mean = lo
        elif new_mean > hi:
            todo.append(f'  → DQS{k} の P・N とも {new_mean - hi:.1f}mm 以上縮める (CLK より長い)')
            new_mean = hi
        else:
            todo.append(f'  → DQS{k} は CLK との差 {clk - new_mean:.1f}mm で範囲内 (伸ばす必要なし)')
    ext = new_mean - dqs   # DQ・DQM を合わせるときの DQS の変化 (+ なら DQS が長くなる)
    for m, v in dv.items():
        if v is None:
            todo.append(f'{m[4:]}: 未配線')
            continue
        v2 = v - ext   # 上の変更をしたあとの DQS を基準にした差
        if abs(v2) > W:
            todo.append(f'{m[4:]} を {abs(v2):.1f}mm {"伸ばす" if v2 < 0 else "縮める"} (DQS{k} を上のとおり直したあとの平均 {new_mean:.1f}mm に合わせる)')
for n, ref, a, rl, c, tot in rows:
    if tot is None or clk is None:
        todo.append(f'{n[4:]}: 未配線')
        continue
    d = clk - tot
    if not (0 <= d <= W):
        adj = d - W / 2   # 許容の真ん中にするための量 (+ なら伸ばす)
        todo.append(f'{n[4:]} を {abs(adj):.1f}mm {"伸ばす" if adj > 0 else "縮める"} (CLK-A/C {d:+.2f} → {W / 2:.1f} 付近へ)')
print()
print('=== やること (長さは、すべて「今から伸ばす・縮める量」) ===')
if todo:
    for t in todo:
        print('  ' + t)
    print('  (DQ・A/C の量は、許容の真ん中に合わせる値。DQS を伸ばす場合、DQ は伸ばしたあとの DQS が基準)')
else:
    print('  なし')
if OUT:
    json.dump({'clk': clk, 'ac': {n: {'ref': r, 'soc': a, 'r': rl, 'mem': c, 'total': t} for n, r, a, rl, c, t in rows}, 'bad': bad}, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
