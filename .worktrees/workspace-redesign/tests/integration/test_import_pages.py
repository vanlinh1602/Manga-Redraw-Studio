import tempfile
import unittest
import struct
import zlib
from pathlib import Path
from PIL import Image
import numpy as np
from core.image_core.import_image import import_image
from core.infrastructure.project_store import ProjectStore
from core.application.import_pages import import_paths

class ImportPagesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = ProjectStore.create(self.root / 'project', 'import test')
        self.addCleanup(self.store.close)

    def test_folder_stable_order_and_independent_errors(self):
        source = self.root / 'Ảnh 한글'; source.mkdir()
        Image.new('RGB', (3,2), 'red').save(source / '10.png')
        Image.new('RGB', (3,2), 'blue').save(source / '2.png')
        (source / 'bad.png').write_bytes(b'bad')
        original = (source / '2.png').read_bytes()
        report = import_paths(self.store, [source])
        self.assertEqual([x.name for x in report], ['2.png','10.png','bad.png'])
        self.assertTrue(report[0].page_id and report[1].page_id)
        self.assertIsNone(report[2].page_id)
        self.assertTrue(report[2].error)
        self.assertEqual((source / '2.png').read_bytes(), original)

    def test_binary_grayscale_png_expands_to_rgb(self):
        path = self.root / 'bw.png'
        Image.new('1', (3,2), 1).save(path)
        page = import_image(path, self.root / 'other-project')
        with Image.open(page.baseline) as image:
            self.assertEqual(image.mode, 'RGB')
            self.assertTrue((np.array(image) == 255).all())

    def test_folder_relative_path_is_kept_as_project_metadata(self):
        source = self.root / 'source'; (source / 'chapter').mkdir(parents=True)
        Image.new('RGB', (3,2), 'red').save(source / 'chapter' / 'p.png')
        report = import_paths(self.store, [source])
        self.assertEqual(report[0].relative_path, 'chapter/p.png')
        metadata = self.store._db.execute('SELECT import_origin_json FROM pages WHERE id=?', (report[0].page_id,)).fetchone()[0]
        self.assertIn('chapter/p.png', metadata)
        self.assertNotIn(str(self.root), metadata)

    def test_decompression_bomb_is_reported_without_blocking_other_files(self):
        folder = self.root / 'input'; folder.mkdir()
        Image.new('RGB', (1,1)).save(folder / 'a.png')
        bomb = bytearray((folder / 'a.png').read_bytes())
        bomb[16:24] = struct.pack('>II', 20000, 20000)
        bomb[29:33] = struct.pack('>I', zlib.crc32(bomb[12:29]))
        (folder / 'bomb.png').write_bytes(bomb)
        report = import_paths(self.store, [folder])
        self.assertIsNotNone(report[0].page_id)
        self.assertIsNone(report[1].page_id)
        self.assertTrue(report[1].error)

    def test_rejects_animated_rotated_cmyk_and_16bit_independently(self):
        folder = self.root / 'invalid'; folder.mkdir()
        Image.new('RGB',(3,2),'white').save(folder/'ok.jpg')
        exif = Image.Exif(); exif[274] = 6
        Image.new('RGB',(3,2),'white').save(folder/'rotated.jpg', exif=exif)
        Image.new('CMYK',(3,2)).save(folder/'cmyk.jpg')
        Image.fromarray(np.ones((2,3), np.uint16)).save(folder/'16.png')
        first = Image.new('RGB',(3,2),'white'); second = Image.new('RGB',(3,2),'black')
        first.save(folder/'animated.webp', save_all=True, append_images=[second], duration=50, loop=0)
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        report = import_paths(self.store, [folder])
        by_name = {r.name: r for r in report}
        self.assertIsNotNone(by_name['ok.jpg'].page_id)
        for name in ['rotated.jpg','cmyk.jpg','16.png','animated.webp']:
            self.assertIsNone(by_name[name].page_id, name)
            self.assertTrue(by_name[name].error, name)
        self.assertEqual(before, {p.name: p.read_bytes() for p in folder.iterdir()})

    def test_static_png_jpeg_webp_and_palette_are_imported(self):
        folder = self.root / 'valid'; folder.mkdir()
        for mode, name in [('RGB','rgb.png'), ('RGBA','rgba.png'), ('L','gray.png'), ('P','palette.png'), ('RGB','photo.jpg'), ('RGB','web.webp')]:
            Image.new(mode,(3,2)).save(folder/name)
        report = import_paths(self.store, [folder])
        self.assertEqual(len(report), 6)
        self.assertTrue(all(x.page_id for x in report))
        for item in report: self.store.verify_page(item.page_id)

    def test_project_pages_symlink_does_not_write_outside_project(self):
        source = self.root / 'input.png'; Image.new('RGB', (2,2)).save(source)
        project = self.root / 'unsafe-project'; project.mkdir()
        outside = self.root / 'outside'; outside.mkdir()
        try:
            (project / 'pages').symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest('Creating symlink requires Windows permission: ' + str(exc))
        with self.assertRaises(ValueError): import_image(source, project)
        self.assertEqual(list(outside.iterdir()), [])

if __name__ == '__main__': unittest.main()
