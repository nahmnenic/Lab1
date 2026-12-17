"""Лабораторная работа № 3, вариант 27. Файловый менеджер."""

import os
import shutil
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk


# Проверка имени при создании и переименовании
def new_path(folder: Path, name: str) -> Path:
    if (
        not name.strip() or name.endswith((".", " "))
        or any(char in name for char in '<>:"/\\|?*')
        or any(ord(char) < 32 for char in name)
    ):
        raise ValueError("Недопустимое имя файла или папки.")

    path = folder / name
    if path.exists() or path.is_symlink():
        raise ValueError("Такое имя уже занято.")

    return path


# Копирование или перемещение выбранного объекта
def transfer(path: Path, folder: Path, move: bool) -> None:
    target = new_path(folder, path.name)
    if path.is_dir() and path.resolve() in target.resolve().parents:
        raise ValueError("Нельзя поместить папку внутрь себя.")

    if move:
        shutil.move(path, target)
    elif path.is_dir():
        shutil.copytree(path, target, symlinks=True)
    else:
        shutil.copy2(path, target)


# Главное окно программы
class FileManager:
    def __init__(self, window: tk.Tk):
        self.window = window
        self.folder = Path.home()
        self.address = tk.StringVar()
        self.status = tk.StringVar()

        window.title("Файловый менеджер")
        window.geometry("860x520")
        window.minsize(600, 320)
        window.report_callback_exception = self.show_error

        self.create_menu()
        self.create_widgets()
        self.window.after_idle(self.refresh)

    def show_error(self, error_type, error, traceback) -> None:
        # Tkinter передаёт сюда исключения из обработчиков событий
        self.address.set(str(self.folder))
        messagebox.showerror("Ошибка", str(error), parent=self.window)

    def create_menu(self) -> None:
        menu = tk.Menu(self.window, tearoff=False)
        self.window.config(menu=menu)

        file_menu = tk.Menu(menu, tearoff=False)
        menu.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Открыть", command=self.open_item)
        self.actions = [
            ("Новый файл", lambda: self.create_item(False)),
            ("Новая папка", lambda: self.create_item(True)),
            ("Переименовать", self.rename_item),
            ("Копировать", lambda: self.transfer_item(False)),
            ("Переместить", lambda: self.transfer_item(True)),
            ("Удалить", self.delete_item)
        ]
        for title, action in self.actions:
            file_menu.add_command(label=title, command=action)

        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.window.destroy)

        view = tk.Menu(menu, tearoff=False)
        menu.add_cascade(label="Вид", menu=view)
        view.add_command(label="Обновить", command=self.refresh)
        for size in ("800x450", "860x520", "1024x640"):
            view.add_command(
                label=size,
                command=lambda value=size: self.window.geometry(value)
            )

    def create_widgets(self) -> None:
        navigation = ttk.Frame(self.window)
        navigation.pack(fill="x", padx=10, pady=10)
        ttk.Button(
            navigation, text="Вверх",
            command=lambda: self.open_folder(self.folder.parent)
        ).pack(side="left")
        entry = ttk.Entry(navigation, textvariable=self.address)
        entry.pack(side="left", fill="x", expand=True, padx=5)
        entry.bind("<Return>", self.go_to_address)
        ttk.Button(
            navigation, text="Перейти", command=self.go_to_address
        ).pack(side="left")

        toolbar = ttk.Frame(self.window)
        toolbar.pack(fill="x", padx=10)
        for title, action in self.actions:
            ttk.Button(toolbar, text=title, command=action).pack(
                side="left", expand=True, fill="x"
            )

        ttk.Label(self.window, textvariable=self.status).pack(
            side="bottom", anchor="w", padx=10, pady=5
        )
        columns = ("Имя", "Тип", "Размер, байт", "Изменён")
        self.table = ttk.Treeview(
            self.window, columns=columns, show="headings",
            selectmode="browse"
        )
        for title, width in zip(columns, (300, 90, 110, 150)):
            self.table.heading(title, text=title, anchor="w")
            self.table.column(title, width=width, stretch=title == "Имя")

        scroll = ttk.Scrollbar(self.window, command=self.table.yview)
        scroll.pack(side="right", fill="y", pady=10)
        self.table.config(yscrollcommand=scroll.set)
        self.table.pack(fill="both", expand=True, padx=10, pady=10)
        self.table.bind("<Double-1>", self.double_click)
        self.table.bind("<Return>", self.open_item)
        self.window.bind("<F5>", self.refresh)

    def go_to_address(self, event=None) -> None:
        path = Path(self.address.get()).expanduser()
        self.open_folder(self.folder / path)

    def refresh(self, event=None) -> None:
        self.open_folder(self.folder)

    # Сначала читаем каталог, чтобы при ошибке сохранить прежний список
    def open_folder(self, folder: Path) -> None:
        folder = folder.resolve()
        rows = []
        for path in folder.iterdir():
            try:
                info = path.lstat()
                date = datetime.fromtimestamp(info.st_mtime)
                if path.is_symlink() or path.is_junction():
                    kind, size = "Ссылка", ""
                elif path.is_dir():
                    kind, size = "Папка", ""
                else:
                    kind, size = "Файл", info.st_size
                modified = date.strftime("%d.%m.%Y %H:%M")
                rows.append((path.name, kind, size, modified))
            except (OSError, OverflowError, ValueError):
                rows.append((path.name, "Недоступен", "", ""))

        rows.sort(key=lambda row: (row[1] != "Папка", row[0].lower()))
        self.folder = folder
        self.address.set(str(folder))
        self.table.delete(*self.table.get_children())
        for row in rows:
            self.table.insert("", "end", iid=row[0], values=row)
        self.status.set(f"Объектов: {len(rows)}")

    def selected_path(self) -> Path:
        selection = self.table.selection()
        if not selection:
            raise ValueError("Выберите файл или папку.")

        return self.folder / selection[0]

    def double_click(self, event) -> None:
        if self.table.identify_row(event.y):
            self.open_item()

    def open_item(self, event=None) -> None:
        path = self.selected_path()
        if path.is_dir():
            self.open_folder(path)
        else:
            os.startfile(path)

    def create_item(self, directory: bool) -> None:
        title = "Новая папка" if directory else "Новый файл"
        name = simpledialog.askstring(title, "Введите имя:")
        if name is None:
            return

        path = new_path(self.folder, name)
        if directory:
            path.mkdir()
        else:
            path.touch(exist_ok=False)
        self.refresh()

    def rename_item(self) -> None:
        path = self.selected_path()
        name = simpledialog.askstring(
            "Переименовать", "Новое имя:", initialvalue=path.name
        )
        if name is None or name == path.name:
            return

        path.rename(new_path(self.folder, name))
        self.refresh()

    def transfer_item(self, move: bool) -> None:
        path = self.selected_path()
        if path.is_symlink() or path.is_junction():
            raise ValueError("Выберите обычный файл или папку.")

        folder = filedialog.askdirectory(
            title="Выберите папку назначения", initialdir=self.folder,
            mustexist=True
        )
        if folder:
            transfer(path, Path(folder), move)
            self.refresh()
            self.status.set(f"{path.name} → {folder}")

    def delete_item(self) -> None:
        path = self.selected_path()
        if not messagebox.askyesno(
            "Удаление", f"Удалить «{path.name}» безвозвратно?",
            default="no"
        ):
            return

        # Удаляем только файлы, ссылки и пустые папки
        if path.is_symlink() or not path.is_dir():
            path.unlink()
        else:
            path.rmdir()
        self.refresh()


def main() -> None:
    window = tk.Tk()
    FileManager(window)
    window.mainloop()


if __name__ == "__main__":
    main()
