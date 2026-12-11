"""合成数据回归，不联网、不读取客户素材。"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_pattern.py"
spec = importlib.util.spec_from_file_location("bead_audit", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
try:
    from PIL import Image
except ImportError:
    Image = None


def fixture():
    return {"width":5,"height":5,
            "grid":[[None]*5,[None,"K1","K1","K1",None],
                    [None,"K1","W1","R1",None],[None,"K1","K1","K1",None],[None]*5],
            "palette":{"K1":{"name":"示意黑","rgb":[0,0,0]},
                       "W1":{"name":"示意白","rgb":[255,255,255]},
                       "R1":{"name":"示意红","rgb":[200,20,40]}},
            "palette_source":{"brand":"synthetic","version":"1","approximate":True},
            "constraints":{"max_colors":3,"min_margin":1,"single_piece":True,"protected_codes":["W1","R1"]},
            "anchors":[{"name":"白色细节","cells":[[3,3,"W1"]]},
                       {"name":"稀有红色细节","cells":[[4,3,"R1"]]}],
            "counts":{"K1":7,"W1":1,"R1":1},"total_beads":9}


class AuditTests(unittest.TestCase):
    def test_white_and_rare_color_counted(self):
        r=mod.audit(fixture());self.assertEqual(r["errors"],[])
        rows={x['code']:x for x in r['shopping']}
        self.assertEqual(rows['W1']['actual'],1)
        self.assertEqual(rows['R1']['purchase'],2)
        self.assertEqual(r['total_beads'],9)
        self.assertEqual(r['margins'],dict(left=1,right=1,top=1,bottom=1))

    def test_missing_anchor_even_if_total_unchanged(self):
        d=fixture();d.pop('counts');d['grid'][2][3]='K1'
        self.assertTrue(any('稀有红色细节' in e for e in mod.audit(d)['errors']))

    def test_unknown_code_empty_string_not_blank(self):
        for bad in ('','missing','null',23,False,[]):
            with self.subTest(bad=bad):
                d=fixture();d['grid'][0][0]=bad
                self.assertTrue(mod.audit(d)['errors'])

    def test_invalid_shape_and_rgb(self):
        for mutate in (lambda d:d.update(width=True),lambda d:d['grid'][0].pop(),
                       lambda d:d['palette']['W1'].update(rgb=[255,255,255,0]),
                       lambda d:d['palette']['W1'].update(rgb=[255,0.5,255])):
            d=fixture();mutate(d);self.assertTrue(mod.audit(d)['errors'])

    def test_constraints_enforced(self):
        for key,value in (('max_colors',2),('min_margin',2),('max_colours',2),
                          ('allowed_codes',['K1','W1']),('single_piece','yes')):
            d=fixture();d['constraints'][key]=value
            self.assertTrue(mod.audit(d)['errors'],key)

    def test_separate_parts(self):
        d=fixture();d.pop('counts');d.pop('total_beads');d['constraints']['min_margin']=0
        d['grid'][0][0]='K1'
        self.assertTrue(any('4邻接' in e for e in mod.audit(d)['errors']))
        d['constraints']['single_piece']=False
        self.assertEqual(mod.audit(d)['errors'],[])

    def test_stale_counts_and_reserve(self):
        d=fixture();d['counts']['K1']=8;self.assertTrue(mod.audit(d)['errors'])
        d=fixture();d['purchase_counts']={'K1':8,'W1':1,'R1':1}
        self.assertTrue(mod.audit(d)['errors'])
        d=fixture();d['counts']['W1']=True;self.assertTrue(mod.audit(d)['errors'])

    def test_stock_unknown_zero_and_exact(self):
        d=fixture();d['inventory']={'W1':0}
        rows={r['code']:r for r in mod.audit(d)['shopping']}
        self.assertEqual(rows['W1']['shortfall'],2)
        self.assertIsNone(rows['K1']['stock']);self.assertIsNone(rows['K1']['shortfall'])
        d['constraints']['inventory_only']=True;self.assertTrue(mod.audit(d)['errors'])
        d['inventory']={'K1':7,'W1':1,'R1':1};self.assertEqual(mod.audit(d)['errors'],[])

    def test_hash_changes_on_single_cell_or_palette(self):
        d=fixture();a=mod.audit(d)
        d['palette']['R1']['rgb'][0]=199;b=mod.audit(d)
        self.assertNotEqual(a['palette_hash'],b['palette_hash'])
        self.assertEqual(a['matrix_hash'],b['matrix_hash'])
        d['grid'][1][1]='R1';d.pop('counts');c=mod.audit(d)
        self.assertNotEqual(b['matrix_hash'],c['matrix_hash'])

    def test_natural_sort_preserves_original_code(self):
        codes=['A10','A2','A01','A1']
        self.assertEqual(sorted(codes,key=mod.natural_key),['A01','A1','A2','A10'])

    def test_cli_json_report_csv_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);src=p/'input.json';out=p/'report.json';csv=p/'counts.csv'
            src.write_text(json.dumps(fixture()))
            command=[sys.executable,str(SCRIPT),str(src),'--report',str(out),'--csv',str(csv)]
            r=subprocess.run(command,capture_output=True);self.assertEqual(r.returncode,0,r.stderr)
            self.assertTrue(json.loads(out.read_text())['passed']);self.assertTrue(csv.read_bytes().startswith(b'\xef\xbb\xbf'))
            d=fixture();d['total_beads']=10;src.write_text(json.dumps(d));csv.unlink()
            r=subprocess.run(command,capture_output=True);self.assertEqual(r.returncode,1);self.assertFalse(csv.exists())
            src.write_text('{');r=subprocess.run(command,capture_output=True)
            self.assertEqual(r.returncode,1);self.assertFalse(json.loads(out.read_text())['passed'])

    def test_cli_refuses_overwriting_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'input.json';p.write_text(json.dumps(fixture()));before=p.read_bytes()
            r=subprocess.run([sys.executable,str(SCRIPT),str(p),'--report',str(p)],capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(before,p.read_bytes())

    @unittest.skipIf(Image is None,'Pillow不可用：预览检查未覆盖')
    def test_preview_checks_entire_cells_and_dimensions(self):
        d=fixture();im=Image.new('RGB',(20,20),'white')
        for y,row in enumerate(d['grid']):
            for x,code in enumerate(row):
                if code:im.paste(tuple(d['palette'][code]['rgb']),(x*4,y*4,(x+1)*4,(y+1)*4))
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'preview.png';im.save(p)
            self.assertEqual(mod.check_preview(d,p,[255]*3)['mismatch_cells'],0)
            im.putpixel((4,4),(0,1,0));im.save(p)
            self.assertEqual(mod.check_preview(d,p,[255]*3)['mismatch_cells'],1)
            Image.new('RGB',(21,20),'white').save(p)
            self.assertTrue(mod.check_preview(d,p,[255]*3)['errors'])

    @unittest.skipIf(Image is None,'Pillow不可用：预览检查未覆盖')
    def test_transparent_empty_but_opaque_white(self):
        d=fixture();im=Image.new('RGBA',(5,5),(30,20,10,0))
        for y,row in enumerate(d['grid']):
            for x,code in enumerate(row):
                if code:im.putpixel((x,y),tuple(d['palette'][code]['rgb'])+(255,))
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'preview.png';im.save(p)
            self.assertEqual(mod.check_preview(d,p,[255]*3)['mismatch_cells'],0)
            im.putpixel((2,2),(255,255,255,0));im.save(p)
            self.assertEqual(mod.check_preview(d,p,[255]*3)['mismatch_cells'],1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
