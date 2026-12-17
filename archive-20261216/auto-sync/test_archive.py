import sys, shutil, tempfile, subprocess as sp
import json, importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
class ArchiveTest(unittest.TestCase):
 def setUp(self):
  folder = tempfile.TemporaryDirectory()
  self.addCleanup(folder.cleanup)
  root=Path(folder.name)
  repo=root/'repo'
  repo.mkdir()
  self.git=lambda *argv: sp.check_output(['git','-C',str(repo),*argv]).decode().strip()
  self.git('init','-q','-b','exp/a17-qpr2-batch3')
  self.git('config','user.name','Local test')
  self.git('config','user.email','test@localhost')
  upstream=root/'upstream'
  sp.run(['git','init','--bare','-q',str(upstream)],check=True)
  self.git('remote','add','github-archive',str(upstream))
  modpath=repo/'archive-20261216'/'auto-sync'/'sync_archive.py'
  modpath.parent.mkdir(parents=True)
  shutil.copyfile(Path(__file__).with_name('sync_archive.py'),modpath)
  self.git('add','archive-20261216')
  self.git('commit','-q','-m','initial')
  spec=importlib.util.spec_from_file_location('fixture',modpath)
  self.m=m=importlib.util.module_from_spec(spec)
  spec.loader.exec_module(m)
  m.PROJECT_SRC=root/'hub'
  m.CAPTURE_SRC=root/'capture'
  m.CENTRAL_SRC=root/'offline'
  m.PROJECT_SRC.mkdir()
  m.CAPTURE_SRC.mkdir()
  m.IMAGE_SPECS=[]
  m.RELEASE_SPECS=[]
  m.Sync.note=lambda self,x:self.log.append(x)
  self.run_sync=lambda:m.Sync().main()
 def test_ff(self):
  with patch.object(self.m.Sync,'private_remote',return_value=True):
   self.assertEqual(self.run_sync(),0)
   a=self.git('rev-parse','HEAD')
   self.assertEqual(self.run_sync(),0)
   self.assertEqual(a,self.git('rev-parse','HEAD'))
   (self.m.CAPTURE_SRC/'test.log').write_text('fixture')
   self.assertEqual(self.run_sync(),0)
   self.assertEqual(self.git('rev-parse','HEAD^'),a)
   self.assertEqual(self.git('rev-parse','HEAD'),self.git('rev-parse','github-archive/exp/a17-qpr2-batch3'))
 def test_refuse_and_resume(self):
  self.assertEqual(self.run_sync(),1)
  a=self.git('rev-parse','HEAD')
  with patch.object(self.m.Sync,'private_remote',return_value=True):
   self.assertEqual(self.run_sync(),0)
   self.assertEqual(a,self.git('rev-parse','github-archive/exp/a17-qpr2-batch3'))
 def test_projection(self):
  m=self.m
  (m.PROJECT_SRC/'LOCKS.json').write_text('{"rev":5,"locks":{"device":"PRIVATE"}}')
  (m.PROJECT_SRC/'.tip').write_text('5 PRIVATE')
  (m.PROJECT_SRC/'HISTORY').mkdir()
  (m.PROJECT_SRC/'HISTORY'/'00000123.json').write_text('{"rev":5,"time":"now","action":"note","prev":"PRIVATE"}')
  sample='u: 10.45.'+'20.10 contact'+'@example.org'
  (m.CAPTURE_SRC/'sample.txt').write_bytes(sample.encode('utf-16'))
  self.assertEqual(m.Sync(push=False).main(),0)
  for f in (m.ARCH/'project').rglob('*'):
   if f.is_file():self.assertNotIn(b'PRIVATE',f.read_bytes())
  body=(m.ARCH/'capture-text'/'sample.txt').read_text(encoding='utf-16')
  self.assertNotIn('10.45',body)
  self.assertNotIn('contact',body)
if __name__=='__main__': unittest.main()
