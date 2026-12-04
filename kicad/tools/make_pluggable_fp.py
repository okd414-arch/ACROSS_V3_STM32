"""DORABO DB2ERC-2.54 (横向きプラガブル端子台の基板側) のフットプリントを作る。

寸法はメーカー図面 DB2ERC-2.54-XXP (2022-11-24)。ピン列を原点の +x に並べ、差し込み口は +y。
穴 1.4 (ピン 0.8 角)、奥行き 10.1 (背面 -1.2 / 差し込み口 +8.9)、幅 N*2.54+1.86。
3D は手元の ext フォルダの STEP を指定する (Git の対象外)。
実行: python make_pluggable_fp.py
"""
import os

KICAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PITCH, BACK, FRONT, SIDE = 2.54, -1.2, 8.9, 2.2
PARTS = {2: 'C2927503', 3: 'C2927504', 7: 'C2927508', 8: 'C2927509', 9: 'C2927510', 10: 'C2927511'}
# 手元の STEP の y・z の位置合わせ。2 極だけモデルの原点が違う
OFFSETS = {
    2: (1.2, 4.05),
    3: (-3.8, 0.0),
    7: (-3.85, 0.0),
    8: (-3.85, 0.0),
    9: (-3.85, 0.0),
    10: (-3.85, 0.0),
}


def name(n):
    return 'TerminalBlock_DORABO_DB2ERC-2.54-%dP_1x%02d_P2.54mm_Horizontal' % (n, n)


def line(a, b, layer, width):
    return ('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %s) (type solid)) (layer "%s"))\n'
            % (a[0], a[1], b[0], b[1], width, layer))


def rect(x0, y0, x1, y1, layer, width):
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return ''.join(line(p[i], p[(i + 1) % 4], layer, width) for i in range(4))


def footprint(n):
    last = (n - 1) * PITCH
    x0, x1, mid = -SIDE, last + SIDE, last / 2
    s = '(footprint "%s"\n  (version 20241229)\n  (generator "make_pluggable_fp")\n  (layer "F.Cu")\n' % name(n)
    s += '  (descr "DORABO DB2ERC-2.54-%dP pluggable terminal block header, right angle, LCSC %s")\n' % (n, PARTS[n])
    s += '  (tags "terminal block pluggable 2.54")\n'
    for prop, val, y, layer in (('Reference', 'REF**', -2.5, 'F.SilkS'), ('Value', name(n), 10.4, 'F.Fab')):
        s += ('  (property "%s" "%s" (at %.3f %.3f 0) (layer "%s")\n'
              '    (effects (font (size 1 1) (thickness 0.15))))\n' % (prop, val, mid, y, layer))
    s += '  (attr through_hole)\n'
    # 周りの文字と重ならないように、シルクは背面の線と 1 番の印だけ
    s += line((x0 + 0.5, BACK - 0.11), (x1 - 0.5, BACK - 0.11), 'F.SilkS', 0.12)
    for a, b in (((x0 - 0.35, 0), (x0 - 0.95, -0.35)), ((x0 - 0.95, -0.35), (x0 - 0.95, 0.35)),
                 ((x0 - 0.95, 0.35), (x0 - 0.35, 0))):
        s += line(a, b, 'F.SilkS', 0.12)
    s += rect(x0, BACK, x1, FRONT, 'F.Fab', 0.1)
    s += rect(x0 - 0.25, BACK - 0.25, x1 + 0.25, FRONT + 0.25, 'F.CrtYd', 0.05)
    for i in range(n):
        s += ('  (pad "%d" thru_hole %s (at %.3f 0) (size 2 2) (drill 1.4) (layers "*.Cu" "*.Mask")'
              ' (remove_unused_layers no))\n' % (i + 1, 'rect' if i == 0 else 'circle', i * PITCH))
    step, (oy, oz) = name(n) + '.step', OFFSETS[n]
    s += ('  (model "${KIPRJMOD}/ACROSS_V3.3dshapes/ext/%s"\n'
          '    (offset (xyz %.2f %.2f %.2f)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n'
          % (step, last / 2, oy, oz))
    return s + ')\n'


if __name__ == '__main__':
    for n in PARTS:
        with open(os.path.join(KICAD, 'ACROSS_V3.pretty', name(n) + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(footprint(n))
        print(name(n), PARTS[n])
