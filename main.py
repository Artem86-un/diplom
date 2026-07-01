import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
import datetime
import json
import os

from schedule_interface import ScheduleFrame

def load_json(filename):
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    else:
        return []


def save_json(filename, data):
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------------------------
# Main Application Class
# ---------------------------

class TransportApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Транспортная система")
        self.geometry("1000x700")

        # ---------------------------
        # Load data for directories and requests
        # ---------------------------
        self.drivers_data = load_json("drivers.json")         # list of driver dicts
        self.vehicles_data = load_json("vehicles.json")       # list of vehicle dicts
        self.trailers_data = load_json("trailers.json")       # list of trailer dicts
        self.requests_data = load_json("requests.json")       # list of request dicts

        # ---------------------------
        # Icons
        # ---------------------------
        self.load_icons()

        # ---------------------------
        # Main Notebook (Tabs at bottom)
        # ---------------------------
        self.tab_control = ttk.Notebook(self)
        self.tab_control.pack(fill='both', expand=True)

        # ---------------------------
        # Create static tabs: Main, Drivers, Vehicles, Trailers
        # ---------------------------
        self.create_main_tab()
        self.create_drivers_tab()
        self.create_vehicles_tab()
        self.create_trailers_tab()

        self.schedule_frame = ScheduleFrame(self.tab_control)
        self.tab_control.add(self.schedule_frame, text="График")

    # ---------------------------
    # Icon loading
    # ---------------------------
    def load_icons(self):
        def load_icon(fname):
            path = os.path.join("icons", fname)
            if os.path.exists(path):
                return tk.PhotoImage(file=path)
            else:
                # placeholder transparent 1x1
                return tk.PhotoImage()

        self.ic_save    = load_icon("save.png")
        self.ic_cancel  = load_icon("cancel.png")
        self.ic_delete  = load_icon("delete.png")
        self.ic_add     = load_icon("add.png")
        self.ic_back    = load_icon("back.png")
        self.ic_edit    = load_icon("edit.png")       # for editing icons if needed

    # ===========================
    # ------- MAIN TAB ----------
    # ===========================
    def create_main_tab(self):
        self.main_frame = ttk.Frame(self.tab_control)
        self.tab_control.add(self.main_frame, text="Главная")

        # Title
        lbl = ttk.Label(self.main_frame, text="Список заявок на транспорт", font=(None, 16))
        lbl.pack(pady=10)

        # Treeview for requests
        cols = ("number", "initiator", "date", "status")
        self.req_tree = ttk.Treeview(self.main_frame, columns=cols, show='headings')
        for col in cols:
            self.req_tree.heading(col, text=col)
            self.req_tree.column(col, width=120)
        self.req_tree.pack(fill='both', expand=True, padx=10, pady=10)
        self.req_tree.bind("<Double-1>", lambda e: self.open_request_tab(editing=True))

        # Buttons below
        btn_frame = ttk.Frame(self.main_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        ttk.Button(btn_frame, text="Создать заявку", image=self.ic_add, compound='left', command=self.open_request_tab).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Удалить заявку", image=self.ic_delete, compound='left', command=self.delete_selected_request).pack(side='left', padx=5)

        self.refresh_request_list()

    def refresh_request_list(self):
        # Clear tree
        for item in self.req_tree.get_children():
            self.req_tree.delete(item)
        # Insert
        for req in self.requests_data:
            self.req_tree.insert("", tk.END, values=(req.get("number", ""), req.get("initiator", ""), req.get("date", ""), req.get("status", "")))

    def delete_selected_request(self):
        sel = self.req_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбрана заявка для удаления")
            return

        # Получаем номер (идентификатор) выделенной заявки в таблице
        vals = self.req_tree.item(sel[0], "values")
        num = vals[0]

        # Ищем объект заявки по номеру в списке self.requests_data
        for i, req in enumerate(self.requests_data):
            if req.get("number") == num:
                # Берём статус из объекта и убираем пробелы по краям, приводим к нижнему регистру
                status_raw = str(req.get("status", ""))
                status = status_raw.strip().casefold()  # casefold() даёт более «жёсткое» приведение к нижнему регистру

                # Сравниваем уже «чистую» строку
                if status != "оформляется".casefold():
                    messagebox.showerror(
                        "Ошибка",
                        "Можно удалить только заявку со статусом 'Оформляется'."
                    )
                    return

                # Если статус корректен, спрашиваем подтверждение
                if messagebox.askyesno("Подтверждение", "Удалить заявку?"):
                    # Удаляем заявку из списка и сохраняем в файл
                    self.requests_data.pop(i)
                    save_json("requests.json", self.requests_data)
                    self.refresh_request_list()
                return

        # Если вдруг не нашли по номеру (на всякий случай)
        messagebox.showerror("Ошибка", "Заявка не найдена.")

    def open_request_tab(self, editing=False):
        # If editing, get selected request data
        req_data = None
        if editing:
            sel = self.req_tree.selection()
            if not sel:
                messagebox.showerror("Ошибка", "Не выбрана заявка для редактирования")
                return
            vals = self.req_tree.item(sel[0], 'values')
            num = vals[0]
            for req in self.requests_data:
                if req.get("number") == num:
                    req_data = req
                    break
            if not req_data:
                messagebox.showerror("Ошибка", "Заявка не найдена.")
                return

        # Create new tab for request:
        tab = ttk.Frame(self.tab_control)
        title = f"Заявка {req_data['number']}" if req_data else "Новая заявка"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_request_form(tab, req_data)

    def build_request_form(self, parent, req_data=None):
        # Parent: frame
        # Toolbar at top with icons only (Save, Delete, Cancel)
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill='x', padx=5, pady=5)
        btn_save = ttk.Button(toolbar, image=self.ic_save, command=lambda: self.save_request(req_data, parent))
        btn_save.pack(side='left', padx=5)
        btn_delete = ttk.Button(toolbar, image=self.ic_delete, command=lambda: self.delete_request_from_tab(req_data, parent))
        btn_delete.pack(side='left', padx=5)
        btn_cancel = ttk.Button(toolbar, image=self.ic_cancel, command=lambda: self.close_tab(parent))
        btn_cancel.pack(side='left', padx=5)

        # Form sections grouped in LabelFrames
        form_canvas = ttk.Frame(parent)
        form_canvas.pack(fill='both', expand=True, padx=10, pady=10)

        # Cargo section
        cargo_frame = ttk.LabelFrame(form_canvas, text="Груз")
        cargo_frame.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
        form_canvas.columnconfigure(0, weight=1)

        labels_cargo = ["Тоннаж", "Длина", "Ширина", "Высота", "Пункт погрузки", "Пункт отгрузки", "Дата начала", "Дата окончания"]
        self.req_cargo_entries = {}
        shops = self.get_shops_list()
        for i, lbl in enumerate(labels_cargo):
            r = i // 2
            c = (i % 2) * 2
            ttk.Label(cargo_frame, text=lbl).grid(row=r, column=c, sticky='w', padx=5, pady=5)
            if lbl in ["Пункт погрузки", "Пункт отгрузки"]:
                cb = ttk.Combobox(cargo_frame, values=shops, width=25)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_cargo_entries[lbl] = cb
            elif lbl in ["Дата начала", "Дата окончания"]:
                de = DateEntry(cargo_frame, date_pattern="dd.MM.yyyy", width=12)
                de.set_date(datetime.datetime.now())
                de.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_cargo_entries[lbl] = de
            else:
                ent = ttk.Entry(cargo_frame, width=25)
                ent.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_cargo_entries[lbl] = ent

        ttk.Label(cargo_frame, text="Содержание заявки").grid(row=4, column=0, sticky='nw', padx=5, pady=5)
        txt = tk.Text(cargo_frame, width=55, height=4)
        txt.grid(row=4, column=1, columnspan=3, padx=5, pady=5)
        self.req_cargo_entries["Содержание"] = txt

        # Helper transport checkbox
        self.need_helper_var = tk.BooleanVar()
        cb_helper = ttk.Checkbutton(cargo_frame, text="Вспомогательный транспорт", variable=self.need_helper_var)
        cb_helper.grid(row=5, columnspan=4, sticky='w', padx=5, pady=5)

        # Transport section
        trans_frame = ttk.LabelFrame(form_canvas, text="Транспорт")
        trans_frame.grid(row=1, column=0, sticky='nsew', padx=5, pady=5)
        form_canvas.rowconfigure(1, weight=1)

        labels_trans = ["Категория ТС", "Марка", "Гос. номер", "Прицеп", "Водитель", "Статус", "План Н/Ч", "Время начала", "Время окончания"]
        self.req_trans_entries = {}
        veh_cats = [v.get("category") for v in self.vehicles_data]
        makes = sorted(list({v.get("make") for v in self.vehicles_data}))
        trailer_list = [t.get("reg_number") for t in self.trailers_data]
        driver_list = [d.get("full_name") for d in self.drivers_data]
        status_list = ["Оформляется", "Исполняется", "Выполнена"]
        hours = [f"{h:02}:00" for h in range(0, 24)]
        for i, lbl in enumerate(labels_trans):
            r = i // 3
            c = (i % 3) * 2
            ttk.Label(trans_frame, text=lbl).grid(row=r, column=c, sticky='w', padx=5, pady=5)
            if lbl == "Категория ТС":
                cb = ttk.Combobox(trans_frame, values=veh_cats, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb
            elif lbl == "Марка":
                cb = ttk.Combobox(trans_frame, values=makes, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb
            elif lbl == "Гос. номер":
                ent = ttk.Entry(trans_frame, width=20)
                ent.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = ent
            elif lbl == "Прицеп":
                cb = ttk.Combobox(trans_frame, values=trailer_list, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb
            elif lbl == "Водитель":
                cb = ttk.Combobox(trans_frame, values=driver_list, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb
            elif lbl == "Статус":
                cb = ttk.Combobox(trans_frame, values=status_list, width=20)
                cb.set("Оформляется")
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb
            elif lbl == "План Н/Ч":
                ent = ttk.Entry(trans_frame, width=20)
                ent.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = ent
            elif lbl == "Время начала":
                cb = ttk.Combobox(trans_frame, values=hours, width=6)
                cb.set("09:00")
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb
            elif lbl == "Время окончания":
                cb = ttk.Combobox(trans_frame, values=hours, width=6)
                cb.set("17:00")
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.req_trans_entries[lbl] = cb

        # If editing existing, load data
        if req_data:
            self.load_request_data(req_data)

    def get_shops_list(self):
        # Placeholder for shops directory; can be hardcoded or loaded from file
        return ["Цех 1", "Цех 2", "Цех 3"]

    def load_request_data(self, req):
        # Populate cargo fields
        for k, widget in self.req_cargo_entries.items():
            val = req.get("cargo", {}).get(k, "")
            if isinstance(widget, DateEntry):
                try:
                    d = datetime.datetime.strptime(val, "%d.%m.%Y")
                    widget.set_date(d)
                except:
                    widget.set_date(datetime.datetime.now())
            elif isinstance(widget, ttk.Combobox):
                widget.set(val)
            elif isinstance(widget, tk.Text):
                widget.delete("1.0", tk.END)
                widget.insert("1.0", val)
            else:
                widget.delete(0, tk.END)
                widget.insert(0, val)
        self.need_helper_var.set(req.get("need_helper", False))

        # Populate transport fields
        for k, widget in self.req_trans_entries.items():
            val = req.get("transport", {}).get(k, "")
            if isinstance(widget, ttk.Combobox):
                widget.set(val)
            else:
                widget.delete(0, tk.END)
                widget.insert(0, val)

    def save_request(self, req_data, parent_tab):
        # Gather data from form
        cargo_dict = {}
        for k, widget in self.req_cargo_entries.items():
            if isinstance(widget, DateEntry):
                cargo_dict[k] = widget.get_date().strftime("%d.%m.%Y")
            elif isinstance(widget, ttk.Combobox):
                cargo_dict[k] = widget.get()
            elif isinstance(widget, tk.Text):
                cargo_dict[k] = widget.get("1.0", tk.END).strip()
            else:
                cargo_dict[k] = widget.get()

        trans_dict = {}
        for k, widget in self.req_trans_entries.items():
            trans_dict[k] = widget.get()

        if req_data:
            # Editing existing
            status = req_data.get("status")
            if status == "Исполняется":
                messagebox.showerror("Ошибка", "Заявка в стадии исполнения, изменения запрещены.")
                return
            if status == "Выполнена":
                messagebox.showerror("Ошибка", "Заявка выполнена, изменения невозможны.")
                return
            # Update fields
            req_data["cargo"] = cargo_dict
            req_data["transport"] = trans_dict
            req_data["need_helper"] = self.need_helper_var.get()
            req_data["status"] = trans_dict.get("Статус", "Оформляется")
        else:
            # New request
            number = f"{len(self.requests_data) + 1:03d}/{datetime.datetime.now().year}"
            new_req = {
                "number": number,
                "initiator": "Инициатор Ф.И.О.",
                "date": datetime.datetime.now().strftime("%d.%m.%Y"),
                "status": "Оформляется",
                "cargo": cargo_dict,
                "transport": trans_dict,
                "need_helper": self.need_helper_var.get()
            }
            self.requests_data.append(new_req)
            req_data = new_req

        save_json("requests.json", self.requests_data)
        messagebox.showinfo("Сохранено", "Заявка успешно сохранена.")
        self.refresh_request_list()
        # Update tab title if new
        idx = self.tab_control.index(parent_tab)
        self.tab_control.tab(idx, text=f"Заявка {req_data['number']}")

    def delete_request_from_tab(self, req_data, parent_tab):
        if not req_data:
            messagebox.showerror("Ошибка", "Нечего удалять.")
            return
        if req_data.get("status") != "Оформляется":
            messagebox.showerror("Ошибка", "Можно удалить только заявку в статусе 'Оформляется'.")
            return
        if messagebox.askyesno("Подтверждение", "Удалить заявку?"):
            self.requests_data.remove(req_data)
            save_json("requests.json", self.requests_data)
            self.refresh_request_list()
            self.close_tab(parent_tab)

    def close_tab(self, tab_frame):
        self.tab_control.forget(tab_frame)

    # ===========================
    # ------- DRIVERS TAB -------
    # ===========================
    def create_drivers_tab(self):
        self.drivers_frame = ttk.Frame(self.tab_control)
        self.tab_control.add(self.drivers_frame, text="Водители")

        lbl = ttk.Label(self.drivers_frame, text="Справочник водителей", font=(None, 16))
        lbl.pack(pady=10)

        cols = ("id", "full_name", "position")
        self.driv_tree = ttk.Treeview(self.drivers_frame, columns=cols, show='headings')
        for col in cols:
            self.driv_tree.heading(col, text=col)
            self.driv_tree.column(col, width=200)
        self.driv_tree.pack(fill='both', expand=True, padx=10, pady=10)
        self.driv_tree.bind("<Double-1>", lambda e: self.open_driver_card())

        btn_frame = ttk.Frame(self.drivers_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        ttk.Button(btn_frame, text="Создать", image=self.ic_add, compound='left', command=self.create_driver_card).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Удалить", image=self.ic_delete, compound='left', command=self.delete_selected_driver).pack(side='left', padx=5)

        self.refresh_driver_list()

    def refresh_driver_list(self):
        for item in self.driv_tree.get_children():
            self.driv_tree.delete(item)
        for drv in self.drivers_data:
            self.driv_tree.insert("", tk.END, values=(drv.get("id"), drv.get("full_name"), drv.get("position")))

    def delete_selected_driver(self):
        sel = self.driv_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбран водитель для удаления")
            return
        vals = self.driv_tree.item(sel[0], 'values')
        did = vals[0]
        for i, drv in enumerate(self.drivers_data):
            if str(drv.get("id")) == str(did):
                if messagebox.askyesno("Подтверждение", "Удалить водителя?"):
                    self.drivers_data.pop(i)
                    save_json("drivers.json", self.drivers_data)
                    self.refresh_driver_list()
                return
        messagebox.showerror("Ошибка", "Водитель не найден.")

    def create_driver_card(self):
        # New blank driver card
        drv = None
        tab = ttk.Frame(self.tab_control)
        title = "Новый Водитель"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_driver_card(tab, drv)

    def open_driver_card(self):
        sel = self.driv_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбран водитель")
            return
        vals = self.driv_tree.item(sel[0], 'values')
        did = vals[0]
        drv = None
        for d in self.drivers_data:
            if str(d.get("id")) == str(did):
                drv = d
                break
        if not drv:
            messagebox.showerror("Ошибка", "Водитель не найден.")
            return
        tab = ttk.Frame(self.tab_control)
        title = f"Водитель {drv.get('id')}"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_driver_card(tab, drv)

    def build_driver_card(self, parent, drv_data=None):
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill='x', padx=5, pady=5)
        btn_save = ttk.Button(toolbar, image=self.ic_save, command=lambda: self.save_driver(drv_data, parent))
        btn_save.pack(side='left', padx=5)
        btn_delete = ttk.Button(toolbar, image=self.ic_delete, command=lambda: self.delete_driver_from_tab(drv_data, parent))
        btn_delete.pack(side='left', padx=5)
        btn_cancel = ttk.Button(toolbar, image=self.ic_cancel, command=lambda: self.close_tab(parent))
        btn_cancel.pack(side='left', padx=5)

        frm = ttk.Frame(parent)
        frm.pack(fill='both', expand=True, padx=10, pady=10)

        # Personal info section
        person_frame = ttk.LabelFrame(frm, text="Физическое лицо / Инфо")
        person_frame.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)

        labels = ["ФИО", "Должность", "Специализация"]
        self.driver_entries = {}
        for i, lbl in enumerate(labels):
            ttk.Label(person_frame, text=lbl).grid(row=i, column=0, sticky='w', padx=5, pady=5)
            ent = ttk.Entry(person_frame, width=40)
            ent.grid(row=i, column=1, sticky='w', padx=5, pady=5)
            self.driver_entries[lbl] = ent

        # License section
        lic_frame = ttk.LabelFrame(frm, text="Водительское удостоверение")
        lic_frame.grid(row=1, column=0, sticky='nsew', padx=5, pady=5)

        lic_labels = ["Серия ВУ", "Номер ВУ", "Дата выдачи", "Действителен до", "Кем выдан"]
        self.lic_entries = {}
        for i, lbl in enumerate(lic_labels):
            r = i // 2
            c = (i % 2) * 2
            ttk.Label(lic_frame, text=lbl).grid(row=r, column=c, sticky='w', padx=5, pady=5)
            if lbl in ["Дата выдачи", "Действителен до"]:
                de = DateEntry(lic_frame, date_pattern="dd.MM.yyyy", width=12)
                de.set_date(datetime.datetime.now())
                de.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.lic_entries[lbl] = de
            else:
                ent = ttk.Entry(lic_frame, width=25)
                ent.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.lic_entries[lbl] = ent

        # If editing, load data
        if drv_data:
            # Fill personal
            self.driver_entries["ФИО"].insert(0, drv_data.get("full_name", ""))
            self.driver_entries["Должность"].insert(0, drv_data.get("position", ""))
            self.driver_entries["Специализация"].insert(0, drv_data.get("specialization", ""))
            # Fill license
            for key in lic_labels:
                val = drv_data.get(key.lower().replace(" ", "_"), "")
                widget = self.lic_entries[key]
                if isinstance(widget, DateEntry):
                    try:
                        dt = datetime.datetime.strptime(val, "%d.%m.%Y")
                        widget.set_date(dt)
                    except:
                        widget.set_date(datetime.datetime.now())
                else:
                    widget.insert(0, val)

    def save_driver(self, drv_data, parent_tab):
        # Collect inputs
        full_name = self.driver_entries["ФИО"].get()
        position = self.driver_entries["Должность"].get()
        spec = self.driver_entries["Специализация"].get()
        lic_info = {}
        for key, widget in self.lic_entries.items():
            if isinstance(widget, DateEntry):
                lic_info[key.lower().replace(" ", "_")] = widget.get_date().strftime("%d.%m.%Y")
            else:
                lic_info[key.lower().replace(" ", "_")] = widget.get()

        if drv_data:
            # update existing
            drv_data["full_name"] = full_name
            drv_data["position"] = position
            drv_data["specialization"] = spec
            for k, v in lic_info.items():
                drv_data[k] = v
        else:
            # new driver
            new_id = len(self.drivers_data) + 1
            new_drv = {
                "id": new_id,
                "full_name": full_name,
                "position": position,
                "specialization": spec,
            }
            new_drv.update(lic_info)
            self.drivers_data.append(new_drv)
            drv_data = new_drv

        save_json("drivers.json", self.drivers_data)
        messagebox.showinfo("Сохранено", "Водитель сохранен.")
        self.refresh_driver_list()
        # Update tab title if new or existing
        idx = self.tab_control.index(parent_tab)
        self.tab_control.tab(idx, text=f"Водитель {drv_data['id']}")

    def delete_driver_from_tab(self, drv_data, parent_tab):
        if not drv_data:
            messagebox.showerror("Ошибка", "Нечего удалять.")
            return
        if messagebox.askyesno("Подтверждение", "Удалить водителя?"):
            self.drivers_data.remove(drv_data)
            save_json("drivers.json", self.drivers_data)
            self.refresh_driver_list()
            self.close_tab(parent_tab)

    # ===========================
    # ------- VEHICLES TAB -------
    # ===========================
    def create_vehicles_tab(self):
        self.veh_frame = ttk.Frame(self.tab_control)
        self.tab_control.add(self.veh_frame, text="Транспорт")

        lbl = ttk.Label(self.veh_frame, text="Справочник транспорта", font=(None, 16))
        lbl.pack(pady=10)

        cols = ("id", "category", "make")
        self.veh_tree = ttk.Treeview(self.veh_frame, columns=cols, show='headings')
        for col in cols:
            self.veh_tree.heading(col, text=col)
            self.veh_tree.column(col, width=200)
        self.veh_tree.pack(fill='both', expand=True, padx=10, pady=10)
        self.veh_tree.bind("<Double-1>", lambda e: self.open_vehicle_card())

        btn_frame = ttk.Frame(self.veh_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        ttk.Button(btn_frame, text="Создать", image=self.ic_add, compound='left', command=self.create_vehicle_card).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Удалить", image=self.ic_delete, compound='left', command=self.delete_selected_vehicle).pack(side='left', padx=5)

        self.refresh_vehicle_list()

    def refresh_vehicle_list(self):
        for item in self.veh_tree.get_children():
            self.veh_tree.delete(item)
        for veh in self.vehicles_data:
            self.veh_tree.insert("", tk.END, values=(veh.get("id"), veh.get("category"), veh.get("make")))

    def delete_selected_vehicle(self):
        sel = self.veh_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбран транспорт для удаления")
            return
        vals = self.veh_tree.item(sel[0], 'values')
        vid = vals[0]
        for i, veh in enumerate(self.vehicles_data):
            if str(veh.get("id")) == str(vid):
                if messagebox.askyesno("Подтверждение", "Удалить транспорт?"):
                    self.vehicles_data.pop(i)
                    save_json("vehicles.json", self.vehicles_data)
                    self.refresh_vehicle_list()
                return
        messagebox.showerror("Ошибка", "Транспорт не найден.")

    def create_vehicle_card(self):
        veh = None
        tab = ttk.Frame(self.tab_control)
        title = "Новый Транспорт"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_vehicle_card(tab, veh)

    def open_vehicle_card(self):
        sel = self.veh_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбран транспорт")
            return
        vals = self.veh_tree.item(sel[0], 'values')
        vid = vals[0]
        veh = None
        for v in self.vehicles_data:
            if str(v.get("id")) == str(vid):
                veh = v
                break
        if not veh:
            messagebox.showerror("Ошибка", "Транспорт не найден.")
            return
        tab = ttk.Frame(self.tab_control)
        title = f"Транспорт {veh.get('id')}"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_vehicle_card(tab, veh)

    def build_vehicle_card(self, parent, veh_data=None):
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill='x', padx=5, pady=5)
        btn_save = ttk.Button(toolbar, image=self.ic_save, command=lambda: self.save_vehicle(veh_data, parent))
        btn_save.pack(side='left', padx=5)
        btn_delete = ttk.Button(toolbar, image=self.ic_delete, command=lambda: self.delete_vehicle_from_tab(veh_data, parent))
        btn_delete.pack(side='left', padx=5)
        btn_cancel = ttk.Button(toolbar, image=self.ic_cancel, command=lambda: self.close_tab(parent))
        btn_cancel.pack(side='left', padx=5)

        frm = ttk.Frame(parent)
        frm.pack(fill='both', expand=True, padx=10, pady=10)

        # Vehicle info
        veh_frame = ttk.LabelFrame(frm, text="Информация о ТС")
        veh_frame.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)

        labels = ["Категория ТС", "Гос. номер", "Гаражный номер", "Марка", "Состояние", "Грузоподъемность"]
        self.veh_entries = {}
        status_opts = ["Исправен", "На ремонте"]
        for i, lbl in enumerate(labels):
            r = i // 2
            c = (i % 2) * 2
            ttk.Label(veh_frame, text=lbl).grid(row=r, column=c, sticky='w', padx=5, pady=5)
            if lbl in ["Категория ТС"]:
                cb = ttk.Combobox(veh_frame, values=["ТТ", "АТ", "Краны", "Грузовые автомобили", "Легковой автомобиль"], width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.veh_entries[lbl] = cb
            elif lbl == "Состояние":
                cb = ttk.Combobox(veh_frame, values=status_opts, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.veh_entries[lbl] = cb
            else:
                ent = ttk.Entry(veh_frame, width=25)
                ent.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.veh_entries[lbl] = ent

        if veh_data:
            # load existing
            self.veh_entries["Категория ТС"].set(veh_data.get("category", ""))
            self.veh_entries["Гос. номер"].insert(0, veh_data.get("reg_number", ""))
            self.veh_entries["Гаражный номер"].insert(0, veh_data.get("garage_number", ""))
            self.veh_entries["Марка"].insert(0, veh_data.get("make", ""))
            self.veh_entries["Состояние"].set(veh_data.get("condition", ""))
            self.veh_entries["Грузоподъемность"].insert(0, veh_data.get("load_capacity", ""))

    def save_vehicle(self, veh_data, parent_tab):
        # gather inputs
        cat = self.veh_entries["Категория ТС"].get()
        reg = self.veh_entries["Гос. номер"].get()
        gar = self.veh_entries["Гаражный номер"].get()
        make = self.veh_entries["Марка"].get()
        cond = self.veh_entries["Состояние"].get()
        load = self.veh_entries["Грузоподъемность"].get()

        if veh_data:
            veh_data["category"] = cat
            veh_data["reg_number"] = reg
            veh_data["garage_number"] = gar
            veh_data["make"] = make
            veh_data["condition"] = cond
            veh_data["load_capacity"] = load
        else:
            new_id = len(self.vehicles_data) + 1
            new_veh = {
                "id": new_id,
                "category": cat,
                "reg_number": reg,
                "garage_number": gar,
                "make": make,
                "condition": cond,
                "load_capacity": load
            }
            self.vehicles_data.append(new_veh)
            veh_data = new_veh

        save_json("vehicles.json", self.vehicles_data)
        messagebox.showinfo("Сохранено", "Транспорт сохранен.")
        self.refresh_vehicle_list()
        idx = self.tab_control.index(parent_tab)
        self.tab_control.tab(idx, text=f"Транспорт {veh_data['id']}")

    def delete_vehicle_from_tab(self, veh_data, parent_tab):
        if not veh_data:
            messagebox.showerror("Ошибка", "Нечего удалять.")
            return
        if messagebox.askyesno("Подтверждение", "Удалить транспорт?"):
            self.vehicles_data.remove(veh_data)
            save_json("vehicles.json", self.vehicles_data)
            self.refresh_vehicle_list()
            self.close_tab(parent_tab)

    # ===========================
    # ------ TRAILERS TAB -------
    # ===========================
    def create_trailers_tab(self):
        self.trl_frame = ttk.Frame(self.tab_control)
        self.tab_control.add(self.trl_frame, text="Прицепы")

        lbl = ttk.Label(self.trl_frame, text="Справочник прицепов", font=(None, 16))
        lbl.pack(pady=10)

        cols = ("id", "reg_number", "make")
        self.trl_tree = ttk.Treeview(self.trl_frame, columns=cols, show='headings')
        for col in cols:
            self.trl_tree.heading(col, text=col)
            self.trl_tree.column(col, width=200)
        self.trl_tree.pack(fill='both', expand=True, padx=10, pady=10)
        self.trl_tree.bind("<Double-1>", lambda e: self.open_trailer_card())

        btn_frame = ttk.Frame(self.trl_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        ttk.Button(btn_frame, text="Создать", image=self.ic_add, compound='left', command=self.create_trailer_card).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Удалить", image=self.ic_delete, compound='left', command=self.delete_selected_trailer).pack(side='left', padx=5)

        self.refresh_trailer_list()

    def refresh_trailer_list(self):
        for item in self.trl_tree.get_children():
            self.trl_tree.delete(item)
        for trl in self.trailers_data:
            self.trl_tree.insert("", tk.END, values=(trl.get("id"), trl.get("reg_number"), trl.get("make")))

    def delete_selected_trailer(self):
        sel = self.trl_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбран прицеп для удаления")
            return
        vals = self.trl_tree.item(sel[0], 'values')
        tid = vals[0]
        for i, trl in enumerate(self.trailers_data):
            if str(trl.get("id")) == str(tid):
                if messagebox.askyesno("Подтверждение", "Удалить прицеп?"):
                    self.trailers_data.pop(i)
                    save_json("trailers.json", self.trailers_data)
                    self.refresh_trailer_list()
                return
        messagebox.showerror("Ошибка", "Прицеп не найден.")

    def create_trailer_card(self):
        trl = None
        tab = ttk.Frame(self.tab_control)
        title = "Новый Прицеп"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_trailer_card(tab, trl)

    def open_trailer_card(self):
        sel = self.trl_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Не выбран прицеп")
            return
        vals = self.trl_tree.item(sel[0], 'values')
        tid = vals[0]
        trl = None
        for t in self.trailers_data:
            if str(t.get("id")) == str(tid):
                trl = t
                break
        if not trl:
            messagebox.showerror("Ошибка", "Прицеп не найден.")
            return
        tab = ttk.Frame(self.tab_control)
        title = f"Прицеп {trl.get('id')}"
        self.tab_control.add(tab, text=title)
        self.tab_control.select(tab)
        self.build_trailer_card(tab, trl)

    def build_trailer_card(self, parent, trl_data=None):
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill='x', padx=5, pady=5)
        btn_save = ttk.Button(toolbar, image=self.ic_save, command=lambda: self.save_trailer(trl_data, parent))
        btn_save.pack(side='left', padx=5)
        btn_delete = ttk.Button(toolbar, image=self.ic_delete, command=lambda: self.delete_trailer_from_tab(trl_data, parent))
        btn_delete.pack(side='left', padx=5)
        btn_cancel = ttk.Button(toolbar, image=self.ic_cancel, command=lambda: self.close_tab(parent))
        btn_cancel.pack(side='left', padx=5)

        frm = ttk.Frame(parent)
        frm.pack(fill='both', expand=True, padx=10, pady=10)

        trl_frame = ttk.LabelFrame(frm, text="Инфо о прицепе")
        trl_frame.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)

        labels = ["ТС", "Марка", "Гос. номер", "Гаражный номер", "Состояние"]
        self.trl_entries = {}
        status_opts = ["Исправен", "На ремонте"]
        veh_list = [v.get("reg_number") for v in self.vehicles_data]
        for i, lbl in enumerate(labels):
            r = i // 2
            c = (i % 2) * 2
            ttk.Label(trl_frame, text=lbl).grid(row=r, column=c, sticky='w', padx=5, pady=5)
            if lbl == "ТС":
                cb = ttk.Combobox(trl_frame, values=veh_list, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.trl_entries[lbl] = cb
            elif lbl == "Состояние":
                cb = ttk.Combobox(trl_frame, values=status_opts, width=20)
                cb.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.trl_entries[lbl] = cb
            else:
                ent = ttk.Entry(trl_frame, width=25)
                ent.grid(row=r, column=c+1, sticky='w', padx=5, pady=5)
                self.trl_entries[lbl] = ent

        if trl_data:
            self.trl_entries["ТС"].set(trl_data.get("vehicle_reg", ""))
            self.trl_entries["Марка"].insert(0, trl_data.get("make", ""))
            self.trl_entries["Гос. номер"].insert(0, trl_data.get("reg_number", ""))
            self.trl_entries["Гаражный номер"].insert(0, trl_data.get("garage_number", ""))
            self.trl_entries["Состояние"].set(trl_data.get("condition", ""))

    def save_trailer(self, trl_data, parent_tab):
        veh_reg = self.trl_entries["ТС"].get()
        make = self.trl_entries["Марка"].get()
        reg = self.trl_entries["Гос. номер"].get()
        gar = self.trl_entries["Гаражный номер"].get()
        cond = self.trl_entries["Состояние"].get()

        if trl_data:
            trl_data["vehicle_reg"] = veh_reg
            trl_data["make"] = make
            trl_data["reg_number"] = reg
            trl_data["garage_number"] = gar
            trl_data["condition"] = cond
        else:
            new_id = len(self.trailers_data) + 1
            new_trl = {
                "id": new_id,
                "vehicle_reg": veh_reg,
                "make": make,
                "reg_number": reg,
                "garage_number": gar,
                "condition": cond
            }
            self.trailers_data.append(new_trl)
            trl_data = new_trl

        save_json("trailers.json", self.trailers_data)
        messagebox.showinfo("Сохранено", "Прицеп сохранен.")
        self.refresh_trailer_list()
        idx = self.tab_control.index(parent_tab)
        self.tab_control.tab(idx, text=f"Прицеп {trl_data['id']}")

    def delete_trailer_from_tab(self, trl_data, parent_tab):
        if not trl_data:
            messagebox.showerror("Ошибка", "Нечего удалять.")
            return
        if messagebox.askyesno("Подтверждение", "Удалить прицеп?"):
            self.trailers_data.remove(trl_data)
            save_json("trailers.json", self.trailers_data)
            self.refresh_trailer_list()
            self.close_tab(parent_tab)


if __name__ == "__main__":
    app = TransportApp()
    app.mainloop()
