"""公開用の STEP に入れる、DB2ERC-2.54 の自作の簡易 3D (箱とピンだけ) を作る。

外形寸法だけから自分で作る。
外形は make_pluggable_fp.py と同じ (幅 N*2.54+1.86、背面 -1.2、差し込み口 +8.9、高さ 8.1)。
差し込み口の中の寸法は見た目のための概略。
実行: python make_pluggable_step.py  (ACROSS_V3.3dshapes に .step を出力)
"""
import os

from make_pluggable_fp import BACK, FRONT, KICAD, PARTS, PITCH, SIDE, name

HEIGHT = 8.1
GREEN, METAL = (0.10, 0.55, 0.25), (0.80, 0.80, 0.82)


class Step:
    def __init__(self):
        self.lines = []

    def add(self, text):
        self.lines.append('#%d=%s;' % (len(self.lines) + 1, text))
        return '#%d' % len(self.lines)

    def point(self, p):
        return self.add("CARTESIAN_POINT('',(%.4f,%.4f,%.4f))" % p)

    def direction(self, d):
        return self.add("DIRECTION('',(%.1f,%.1f,%.1f))" % d)

    def box(self, lo, hi):
        """直方体の B-rep を作る"""
        v = [tuple((hi if i >> k & 1 else lo)[k] for k in range(3)) for i in range(8)]
        vertex = [self.add("VERTEX_POINT('',%s)" % self.point(p)) for p in v]
        edges = {}

        def edge(a, b):
            key = (min(a, b), max(a, b))
            if key not in edges:
                p, q = v[key[0]], v[key[1]]
                length = sum(abs(q[k] - p[k]) for k in range(3))
                d = tuple((q[k] - p[k]) / length for k in range(3))
                vec = self.add("VECTOR('',%s,1.)" % self.direction(d))
                line = self.add("LINE('',%s,%s)" % (self.point(p), vec))
                edges[key] = self.add("EDGE_CURVE('',%s,%s,%s,.T.)" % (vertex[key[0]], vertex[key[1]], line))
            return self.add("ORIENTED_EDGE('',*,*,%s,%s)" % (edges[key], '.T.' if a < b else '.F.'))

        faces = []
        # 外から見て反時計回りの頂点の並びと、外向きの法線
        for loop, n, x in (((0, 2, 3, 1), (0, 0, -1), (1, 0, 0)), ((4, 5, 7, 6), (0, 0, 1), (1, 0, 0)),
                           ((0, 1, 5, 4), (0, -1, 0), (1, 0, 0)), ((2, 6, 7, 3), (0, 1, 0), (1, 0, 0)),
                           ((0, 4, 6, 2), (-1, 0, 0), (0, 1, 0)), ((1, 3, 7, 5), (1, 0, 0), (0, 1, 0))):
            oriented = [edge(loop[i], loop[(i + 1) % 4]) for i in range(4)]
            bound = self.add("EDGE_LOOP('',(%s))" % ','.join(oriented))
            bound = self.add("FACE_OUTER_BOUND('',%s,.T.)" % bound)
            axis = self.add("AXIS2_PLACEMENT_3D('',%s,%s,%s)"
                            % (self.point(v[loop[0]]), self.direction(n), self.direction(x)))
            plane = self.add("PLANE('',%s)" % axis)
            faces.append(self.add("ADVANCED_FACE('',(%s),%s,.T.)" % (bound, plane)))
        shell = self.add("CLOSED_SHELL('',(%s))" % ','.join(faces))
        return self.add("MANIFOLD_SOLID_BREP('',%s)" % shell)

    def style(self, solid, rgb):
        colour = self.add("COLOUR_RGB('',%.2f,%.2f,%.2f)" % rgb)
        fill = self.add("FILL_AREA_STYLE_COLOUR('',%s)" % colour)
        fill = self.add("FILL_AREA_STYLE('',(%s))" % fill)
        fill = self.add("SURFACE_STYLE_FILL_AREA(%s)" % fill)
        side = self.add("SURFACE_SIDE_STYLE('',(%s))" % fill)
        usage = self.add("SURFACE_STYLE_USAGE(.BOTH.,%s)" % side)
        assign = self.add("PRESENTATION_STYLE_ASSIGNMENT((%s))" % usage)
        return self.add("STYLED_ITEM('',(%s),%s)" % (assign, solid))


def boxes(n):
    """(lo, hi, 色) の並び。3D の座標は y がフットプリントと逆向き"""
    x0, x1 = -SIDE, (n - 1) * PITCH + SIDE
    back, front = -BACK, -FRONT
    mouth = front + 6.5  # 差し込み口の奥
    out = [((x0, mouth, 0), (x1, back, HEIGHT), GREEN),
           ((x0, front, 0), (x1, mouth, 1.2), GREEN),
           ((x0, front, HEIGHT - 1.2), (x1, mouth, HEIGHT), GREEN),
           ((x0, front, 1.2), (x0 + 0.8, mouth, HEIGHT - 1.2), GREEN),
           ((x1 - 0.8, front, 1.2), (x1, mouth, HEIGHT - 1.2), GREEN)]
    for i in range(n):
        x = i * PITCH
        out.append(((x - 0.4, -0.4, -3.5), (x + 0.4, 0.4, 0), METAL))
        out.append(((x - 0.4, front + 1.0, 3.65), (x + 0.4, mouth, 4.45), METAL))
    return out


def step_text(n):
    s = Step()
    app = s.add("APPLICATION_CONTEXT('automotive design')")
    s.add("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,%s)" % app)
    ctx = s.add("PRODUCT_CONTEXT('',%s,'mechanical')" % app)
    product = s.add("PRODUCT('%s','%s','',(%s))" % (name(n), name(n), ctx))
    form = s.add("PRODUCT_DEFINITION_FORMATION('','',%s)" % product)
    dctx = s.add("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % app)
    definition = s.add("PRODUCT_DEFINITION('design','',%s,%s)" % (form, dctx))
    shape = s.add("PRODUCT_DEFINITION_SHAPE('','',%s)" % definition)
    mm = s.add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad = s.add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    sr = s.add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    unc = s.add("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-6),%s,'distance_accuracy_value','')" % mm)
    geo = s.add("(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s))"
                "GLOBAL_UNIT_ASSIGNED_CONTEXT((%s,%s,%s))REPRESENTATION_CONTEXT('',''))" % (unc, mm, rad, sr))
    origin = s.add("AXIS2_PLACEMENT_3D('',%s,%s,%s)"
                   % (s.point((0, 0, 0)), s.direction((0, 0, 1)), s.direction((1, 0, 0))))
    solids, styles = [], []
    for lo, hi, rgb in boxes(n):
        solid = s.box(lo, hi)
        solids.append(solid)
        styles.append(s.style(solid, rgb))
    rep = s.add("ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s,%s),%s)" % (origin, ','.join(solids), geo))
    s.add("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (shape, rep))
    s.add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s)" % (','.join(styles), geo))
    head = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('simplified terminal block'),'2;1');\n"
            "FILE_NAME('%s.step','',(''),(''),'make_pluggable_step.py','','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n" % name(n))
    return head + '\n'.join(s.lines) + '\nENDSEC;\nEND-ISO-10303-21;\n'


if __name__ == '__main__':
    for n in PARTS:
        with open(os.path.join(KICAD, 'ACROSS_V3.3dshapes', name(n) + '.step'), 'w', encoding='ascii', newline='\n') as f:
            f.write(step_text(n))
        print(name(n))
