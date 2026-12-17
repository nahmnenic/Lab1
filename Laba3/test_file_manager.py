import tkinter as tk
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from file_manager import FileManager, new_path, transfer


class FileManagerTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.file = self.folder / "текст.txt"
        self.file.write_text("Пример", encoding="utf-8")
        self.target = self.folder / "Копии"
        self.target.mkdir()

        window = tk.Tk()
        window.withdraw()
        self.addCleanup(window.destroy)
        self.app = FileManager(window)
        self.app.open_folder(self.folder)
        window.update()

    def test_invalid_name(self):
        for name in ("", "..", "a/b", "a\\b", "a:", "текст.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                new_path(self.folder, name)

    def test_copy_and_move(self):
        transfer(self.file, self.target, False)
        copy = self.target / self.file.name
        self.assertEqual(copy.read_text(encoding="utf-8"), "Пример")
        with self.assertRaises(ValueError):
            transfer(self.file, self.target, True)
        self.assertTrue(self.file.exists())
        copy.unlink()
        transfer(self.file, self.target, True)
        self.assertTrue(copy.exists())
        self.assertFalse(self.file.exists())

    def test_copy_inside_folder(self):
        with self.assertRaises(ValueError):
            transfer(self.target, self.target, False)

    def test_navigation(self):
        self.app.table.selection_set(self.target.name)
        self.app.open_item()
        self.assertEqual(self.app.folder, self.target)
        self.app.address.set("..")
        self.app.go_to_address()
        self.assertEqual(self.app.folder, self.folder)

    @patch("file_manager.messagebox.showerror")
    def test_error_dialog(self, error):
        window = self.app.window
        menu = window.nametowidget(str(window["menu"]))
        file_menu = menu.nametowidget(str(menu.entrycget(0, "menu")))
        file_menu.invoke(0)
        error.assert_called_once()
        self.assertTrue(self.app.window.winfo_exists())

    @patch("file_manager.messagebox.askyesno", return_value=True)
    def test_nonempty_folder(self, confirm):
        transfer(self.file, self.target, False)
        self.app.table.selection_set(self.target.name)
        with self.assertRaises(OSError):
            self.app.delete_item()
        self.assertTrue((self.target / self.file.name).exists())

    @patch("file_manager.messagebox.askyesno", side_effect=[False, True])
    @patch("file_manager.simpledialog.askstring", side_effect=["a", "b"])
    def test_create_rename_delete(self, name, confirm):
        self.app.create_item(True)
        self.app.table.selection_set("a")
        self.app.rename_item()
        self.app.table.selection_set("b")
        self.app.delete_item()
        self.assertTrue((self.folder / "b").is_dir())
        self.app.delete_item()
        self.assertFalse((self.folder / "b").exists())


if __name__ == "__main__":
    unittest.main()
