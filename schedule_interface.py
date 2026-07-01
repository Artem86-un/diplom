# schedule_frame.py

import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
import datetime
import json
import os


class ScheduleFrame(ttk.Frame):
    """
    Frame, который встраивается в основной ttk.Notebook как вкладка «График».
    Повторяет логику из ScheduleWindow, но упакован как Frame, а не Toplevel.
    """

    def __init__(self, parent_notebook, *args, **kwargs):
        """
        parent_notebook — это контейнер ttk.Notebook, в который будем добавлять этот Frame.
        """
        super().__init__(parent_notebook, *args, **kwargs)

        # Словари для хранения виджетов (по каждой категории)
        self.filter_vars = {}   # Combobox StringVar для фильтрации
        self.trans_trees = {}   # Treeview: слева — перечень транспорта
        self.plan_trees = {}    # Treeview: справа — детализация графика

        # Загружаем данные из JSON-файлов
        self.requests_data = []
        self.vehicles_data = []
        self.load_data()

        # Строим содержимое: Notebook внутри этой вкладки
        self.create_notebook()

    def load_data(self):
        """
        Загружает из файлов requests.json и vehicles.json список заявок и список транспорта.
        Если файлов нет, создаёт пустые списки.
        """
        # — Заявки —
        if os.path.exists("requests.json"):
            try:
                with open("requests.json", "r", encoding="utf-8") as f:
                    self.requests_data = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.requests_data = []
        else:
            self.requests_data = []

        # — Транспорт —
        if os.path.exists("vehicles.json"):
            try:
                with open("vehicles.json", "r", encoding="utf-8") as f:
                    self.vehicles_data = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.vehicles_data = []
        else:
            self.vehicles_data = []

    def save_requests(self):
        """
        Сохраняет флаг "included_in_schedule" (и любые правки) обратно в requests.json.
        """
        try:
            with open("requests.json", "w", encoding="utf-8") as f:
                json.dump(self.requests_data, f, ensure_ascii=False, indent=2)
        except IOError as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить requests.json:\n{e}")
        else:
            messagebox.showinfo("Сохранено", "График успешно сохранён в requests.json")

    def create_notebook(self):
        """
        Создаёт внутри себя ttk.Notebook с вкладками по категориям:
          «ТТ», «АТ», «Краны», «Грузовые автомобили», «Легковой автомобиль».
        """
        # Основной notebook внутри этой вкладки
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=5, pady=5)

        categories = [
            ("ТТ", "электрокара грузовая"),
            ("АТ", "автобусы необщего пользования"),
            ("Краны", "автомобильные краны"),
            ("Грузовые автомобили", "грузовые автомобили"),
            ("Легковой автомобиль", "легковые автомобили")
        ]

        for (cat_key, cat_desc) in categories:
            frame = ttk.Frame(self.nb)
            self.nb.add(frame, text=cat_key)
            self.create_category_tab(frame, cat_key)

    def create_category_tab(self, parent, category):
        """
        Строит внутри parent (Frame) всё содержимое вкладки для указанной category.
        """
        # — 1) Фильтр —
        filter_frame = ttk.Frame(parent)
        filter_frame.pack(fill="x", pady=(10, 5), padx=10)

        ttk.Label(filter_frame, text="Транспорт:").pack(side="left")
        # Список «Гос. номер» всех ТС данной категории
        transport_numbers = [
            v.get("Гос. номер", "")
            for v in self.vehicles_data
            if v.get("Категория ТС", "") == category
        ]
        transport_numbers.sort()

        var = tk.StringVar(value="")
        cb = ttk.Combobox(
            filter_frame,
            textvariable=var,
            values=transport_numbers,
            state="readonly",
            width=15
        )
        cb.pack(side="left", padx=5)
        cb.bind("<<ComboboxSelected>>", lambda e, cat=category: self.update_schedule(cat))

        self.filter_vars[category] = var

        # — 2) Основная область (левый список ТС + правый календарь) —
        display_frame = ttk.Frame(parent)
        display_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # 2.1) Левый Treeview — перечень транспорта
        left_frame = ttk.Frame(display_frame)
        left_frame.pack(side="left", fill="y", padx=(0, 5))

        ttk.Label(left_frame, text="Перечень транспорта").pack(anchor="nw")
        cols_t = ("Гос. номер", "Марка")
        tr_tree = ttk.Treeview(
            left_frame,
            columns=cols_t,
            show="headings",
            height=12
        )
        for col in cols_t:
            tr_tree.heading(col, text=col)
            tr_tree.column(col, width=100, anchor="center")
        tr_tree.pack(fill="both", expand=True)

        # Заполняем список транспорта
        for v in self.vehicles_data:
            if v.get("Категория ТС", "") == category:
                tr_tree.insert("", "end", values=(
                    v.get("Гос. номер", ""),
                    v.get("Марка", "")
                ))
        self.trans_trees[category] = tr_tree

        # 2.2) Правый Calendar
        right_frame = ttk.Frame(display_frame)
        right_frame.pack(side="left", fill="both", expand=True)

        ttk.Label(right_frame, text="Календарь (текущий месяц)").pack(anchor="nw")
        today = datetime.date.today()
        cal = Calendar(
            right_frame,
            selectmode="day",
            year=today.year,
            month=today.month,
            day=today.day
        )
        cal.pack(fill="both", expand=True, pady=(5, 0))
        self.cal = cal  # если впоследствии понадобится доступ

        # — 3) Часы работы —
        hours_frame = ttk.Frame(parent)
        hours_frame.pack(fill="x", padx=10, pady=5)
        ttk.Label(
            hours_frame,
            text="Часы работы транспорта в день: 09:00 – 17:00"
        ).pack(anchor="w")

        # — 4) Детализация графика —
        detail_frame = ttk.LabelFrame(parent, text="Детализация графика")
        detail_frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        cols = (
            "№", "Рег.номер", "План.дата",
            "Тоннаж", "Длина", "Ширина", "Высота",
            "Транспорт", "Прицеп", "Водитель",
            "Время", "Включить"
        )
        plan_tree = ttk.Treeview(
            detail_frame,
            columns=cols,
            show="headings",
            height=8
        )
        for col in cols:
            plan_tree.heading(col, text=col)
            # Примерная ширина колонок
            if col == "№":
                width = 40
            elif col in ("Рег.номер", "План.дата", "Тоннаж", "Транспорт", "Время"):
                width = 100
            elif col == "Включить":
                width = 60
            else:
                width = 80
            plan_tree.column(col, width=width, anchor="center")

        plan_tree.pack(fill="both", expand=True, pady=(5, 0))
        self.plan_trees[category] = plan_tree

        # Заполняем детализацию данными
        self.populate_plan_tree(category)

        # — 5) Кнопки «Обновить» / «Сохранить» —
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(
            btn_frame,
            text="Обновить",
            command=lambda cat=category: self.update_for_category(cat)
        ).pack(side="left", padx=5)

        ttk.Button(
            btn_frame,
            text="Сохранить",
            command=self.save_schedule
        ).pack(side="left", padx=5)

    def populate_plan_tree(self, category):
        """
        Заполняет Treeview детализации (self.plan_trees[category]) всеми заявками,
        у которых req['transport']['Категория ТС'] == category.
        Колонка 'Включить' = "Да", если req.get('included_in_schedule', False) == True, иначе "Нет".
        """
        tree = self.plan_trees[category]
        # Сначала очистим старые записи
        for iid in tree.get_children():
            tree.delete(iid)

        counter = 0
        for req in self.requests_data:
            if req.get("transport", {}).get("Категория ТС", "") != category:
                continue
            counter += 1
            regnum = req.get("number", "")
            plan_date = req.get("cargo", {}).get("Дата начала", "")
            cargo = req.get("cargo", {})
            ton    = cargo.get("Тоннаж", "")
            length = cargo.get("Длина", "")
            width  = cargo.get("Ширина", "")
            height = cargo.get("Высота", "")
            transport = req.get("transport", {}).get("Категория ТС", "")
            trailer   = req.get("transport", {}).get("Прицеп", "")
            driver    = req.get("transport", {}).get("Водитель", "")
            st_time   = req.get("transport", {}).get("Время начала", "")
            en_time   = req.get("transport", {}).get("Время окончания", "")
            time_str  = f"{st_time}-{en_time}" if (st_time and en_time) else ""
            included  = "Да" if req.get("included_in_schedule", False) else "Нет"

            tree.insert(
                "",
                "end",
                values=(
                    counter, regnum, plan_date,
                    ton, length, width, height,
                    transport, trailer, driver,
                    time_str, included
                )
            )

    def update_for_category(self, category):
        """
        Полная перезагрузка данных из JSON и обновление списков:
         — перечень транспорта (левое дерево) и детализация (правое дерево).
        """
        self.load_data()  # перечитываем файлы
        # — Обновляем перечень транспорта:
        tr_tree = self.trans_trees[category]
        for iid in tr_tree.get_children():
            tr_tree.delete(iid)
        for v in self.vehicles_data:
            if v.get("Категория ТС", "") == category:
                tr_tree.insert("", "end", values=(
                    v.get("Гос. номер", ""),
                    v.get("Марка", "")
                ))

        # — Обновляем детализацию:
        self.populate_plan_tree(category)
        messagebox.showinfo("Обновлено", f"Вкладка «{category}» обновлена")

    def update_schedule(self, category):
        """
        Вызывается при выборе конкретного TС из Combobox (фильтр).
        Если выбрано конкретное «Гос. номер», то фильтруем детализацию по нему.
        """
        sel_number = self.filter_vars[category].get()
        tree = self.plan_trees[category]
        for iid in tree.get_children():
            tree.delete(iid)

        counter = 0
        for req in self.requests_data:
            if req.get("transport", {}).get("Категория ТС", "") != category:
                continue
            num = req.get("transport", {}).get("Гос. номер", "")
            if sel_number and (num != sel_number):
                continue

            counter += 1
            regnum = req.get("number", "")
            plan_date = req.get("cargo", {}).get("Дата начала", "")
            cargo = req.get("cargo", {})
            ton    = cargo.get("Тоннаж", "")
            length = cargo.get("Длина", "")
            width  = cargo.get("Ширина", "")
            height = cargo.get("Высота", "")
            transport = req.get("transport", {}).get("Категория ТС", "")
            trailer   = req.get("transport", {}).get("Прицеп", "")
            driver    = req.get("transport", {}).get("Водитель", "")
            st_time   = req.get("transport", {}).get("Время начала", "")
            en_time   = req.get("transport", {}).get("Время окончания", "")
            time_str  = f"{st_time}-{en_time}" if (st_time and en_time) else ""
            included  = "Да" if req.get("included_in_schedule", False) else "Нет"

            tree.insert(
                "",
                "end",
                values=(
                    counter, regnum, plan_date,
                    ton, length, width, height,
                    transport, trailer, driver,
                    time_str, included
                )
            )

    def save_schedule(self):
        """
        Пробегаем по всем вкладкам (self.plan_trees) и сохраняем
        флаги included_in_schedule («Включить») обратно в requests.json.
        """
        for category, tree in self.plan_trees.items():
            for iid in tree.get_children():
                vals = tree.item(iid, "values")
                regnum = vals[1]   # во второй колонке («Рег.номер») — номер заявки
                inc    = vals[-1]  # последняя колонка – «Включить» (“Да”/“Нет”)
                for req in self.requests_data:
                    if req.get("number", "") == regnum:
                        req["included_in_schedule"] = True if (inc == "Да") else False
                        break

        # Записываем обратно в JSON
        self.save_requests()
