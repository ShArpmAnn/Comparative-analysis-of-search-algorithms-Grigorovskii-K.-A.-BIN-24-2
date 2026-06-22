"""
Сравнительный анализ алгоритмов поиска: линейный, бинарный, поиск прыжками.
Визуализация, подсчёт сравнений, бенчмарк и экспорт в CSV.
Для сборки в .exe (без необходимости Python) используйте PyInstaller:
    pip install pyinstaller
    pyinstaller --onefile --windowed search_compare.py
После выполнения появится папка dist, в ней исполняемый файл.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import random
import math
import csv
import threading
import queue

# ------------------------- Алгоритмы поиска -------------------------
def linear_search(arr, target):
    #Возвращает (индекс_найденного, число_сравнений, список_проверенных_индексов)
    comparisons = 0
    steps = []
    for i, val in enumerate(arr):
        comparisons += 1
        steps.append(i)
        if val == target:
            return i, comparisons, steps
    return -1, comparisons, steps

def binary_search(arr, target):
    #Бинарный поиск по отсортированному массиву
    left, right = 0, len(arr) - 1
    comparisons = 0
    steps = []
    while left <= right:
        mid = (left + right) // 2
        comparisons += 1
        steps.append(mid)
        if arr[mid] == target:
            return mid, comparisons, steps
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1, comparisons, steps

def jump_search(arr, target):
    #Поиск прыжками по отсортированному массиву.
    n = len(arr)
    if n == 0:
        return -1, 0, []
    step = int(math.sqrt(n))
    comparisons = 0
    steps = []
    prev = 0
    # прыжки
    while prev < n and arr[min(prev + step, n) - 1] < target:
        comparisons += 1
        steps.append(min(prev + step, n) - 1)   # проверяем правую границу блока
        prev += step
    # линейный поиск внутри блока
    end = min(prev + step, n)
    for i in range(prev, end):
        comparisons += 1
        steps.append(i)
        if arr[i] == target:
            return i, comparisons, steps
    return -1, comparisons, steps

# ------------------------- Основное окно приложения -------------------------
class SearchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Сравнительный анализ алгоритмов поиска")
        self.root.geometry("900x600")

        self.array = []                 # текущий отсортированный массив
        self.current_colors = []
        self.after_id = None

        # Верхняя панель управления
        top_frame = tk.Frame(root)
        top_frame.pack(pady=5)

        tk.Label(top_frame, text="Размер массива:").pack(side=tk.LEFT)
        self.size_var = tk.IntVar(value=50)
        size_scale = tk.Scale(top_frame, from_=10, to=200, orient=tk.HORIZONTAL,
                              variable=self.size_var, length=150)
        size_scale.pack(side=tk.LEFT, padx=5)

        tk.Label(top_frame, text="Искомое значение:").pack(side=tk.LEFT)
        self.target_entry = tk.Entry(top_frame, width=8)
        self.target_entry.pack(side=tk.LEFT, padx=5)

        gen_btn = tk.Button(top_frame, text="Сгенерировать массив", command=self.generate_array)
        gen_btn.pack(side=tk.LEFT, padx=10)

        # Кнопки алгоритмов
        mid_frame = tk.Frame(root)
        mid_frame.pack(pady=5)

        btn_lin = tk.Button(mid_frame, text="Линейный поиск", command=lambda: self.start_search('linear'))
        btn_lin.pack(side=tk.LEFT, padx=5)
        btn_bin = tk.Button(mid_frame, text="Бинарный поиск", command=lambda: self.start_search('binary'))
        btn_bin.pack(side=tk.LEFT, padx=5)
        btn_jmp = tk.Button(mid_frame, text="Поиск прыжками", command=lambda: self.start_search('jump'))
        btn_jmp.pack(side=tk.LEFT, padx=5)

        # Холст для визуализации массива
        self.canvas = tk.Canvas(root, bg='white', height=300)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.canvas.bind("<Configure>", lambda e: self.draw_array(self.current_colors))

        # Нижняя панель (статус, сравнения, бенчмарк)
        bottom_frame = tk.Frame(root)
        bottom_frame.pack(fill=tk.X, padx=10, pady=5)

        self.status_label = tk.Label(bottom_frame, text="Статус: ожидание", anchor='w')
        self.status_label.pack(side=tk.LEFT)

        self.comparisons_label = tk.Label(bottom_frame, text="Сравнений: -", anchor='w')
        self.comparisons_label.pack(side=tk.LEFT, padx=20)

        bench_btn = tk.Button(bottom_frame, text="Бенчмарк и экспорт CSV", command=self.open_benchmark)
        bench_btn.pack(side=tk.RIGHT)

        self.generate_array()

    def generate_array(self):
        #Генерация нового отсортированного массива
        size = self.size_var.get()
        if size < 10:
            size = 10
            self.size_var.set(10)
        self.array = sorted(random.sample(range(1, max(20, size * 5)), size))
        self.current_colors = ['lightblue'] * len(self.array)
        self.stop_animation()
        self.draw_array(self.current_colors)
        self.status_label.config(text="Статус: массив сгенерирован")
        self.comparisons_label.config(text="Сравнений: -")

    def draw_array(self, colors):
        #Отрисовка массива на холсте — подписи всегда над столбцами
        self.canvas.delete("all")
        n = len(self.array)
        if n == 0:
            return
        c_width = self.canvas.winfo_width()
        c_height = self.canvas.winfo_height()
        if c_width < 20 or c_height < 20:
            return

        margin = 10
        top_margin_for_label = 30
        bar_width = max(1, (c_width - 2 * margin) // n)
        max_val = max(self.array) if self.array else 1

        # Доступная высота для столбцов = высота холста - нижний отступ - верхний резерв
        avail_height = c_height - margin - top_margin_for_label

        for i, val in enumerate(self.array):
            x0 = margin + i * bar_width
            y_bottom = c_height - margin
            bar_height = (val / max_val) * avail_height
            y_top = y_bottom - bar_height
            color = colors[i] if i < len(colors) else 'lightblue'
            self.canvas.create_rectangle(x0, y_bottom, x0 + bar_width, y_top,
                                         fill=color, outline='black')

            label_y = y_top - 8
            if bar_width > 15:
                self.canvas.create_text(x0 + bar_width / 2, label_y,
                                        text=str(val), anchor=tk.S, font=('Arial', 8))
            else:
                self.canvas.create_text(x0 + bar_width / 2, y_top + 15,
                                        text=str(val), angle=90, font=('Arial', 7))


            if bar_width > 15:
                self.canvas.create_text(x0 + bar_width / 2, y_bottom + 10,
                                        text=str(i), anchor=tk.N, font=('Arial', 7))

    def start_search(self, algorithm):
        #Запуск выбранного алгоритма поиска с анимацией
        if not self.array:
            return
        target_str = self.target_entry.get().strip()
        if target_str == '':
            target = random.choice(self.array)
            self.target_entry.delete(0, tk.END)
            self.target_entry.insert(0, str(target))
        else:
            try:
                target = int(target_str)
            except ValueError:
                self.status_label.config(text="Ошибка: введите целое число")
                return

        self.stop_animation()
        # Запуск соответствующего алгоритма
        if algorithm == 'linear':
            found_index, comps, steps = linear_search(self.array, target)
        elif algorithm == 'binary':
            found_index, comps, steps = binary_search(self.array, target)
        elif algorithm == 'jump':
            found_index, comps, steps = jump_search(self.array, target)
        else:
            return

        self.animate_search(steps, found_index, comps)

    def stop_animation(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def animate_search(self, steps, found_index, total_comparisons):
        #Запуск пошаговой анимации по списку проверенных индексов
        self.stop_animation()
        self.animation_steps = steps
        self.animation_found_index = found_index
        self.animation_comparisons = total_comparisons
        self.animation_step_idx = 0
        self.current_colors = ['lightblue'] * len(self.array)
        self.status_label.config(text="Поиск выполняется...")
        self.comparisons_label.config(text=f"Сравнений: {total_comparisons}")
        self.run_animation_step()

    def run_animation_step(self):
        #Один шаг анимации (подсветка текущего индекса)
        if self.animation_step_idx < len(self.animation_steps):
            idx = self.animation_steps[self.animation_step_idx]
            # Все предыдущие проверенные индексы делаем оранжевыми
            for i in range(self.animation_step_idx):
                prev_idx = self.animation_steps[i]
                self.current_colors[prev_idx] = 'orange'
            # Текущий индекс – жёлтый
            self.current_colors[idx] = 'yellow'
            self.draw_array(self.current_colors)
            self.animation_step_idx += 1
            self.after_id = self.root.after(300, self.run_animation_step)
        else:
            # Анимация завершена
            if self.animation_found_index != -1:
                self.current_colors[self.animation_found_index] = 'green'
                self.status_label.config(text=f"Найдено! Индекс: {self.animation_found_index}")
            else:
                if self.animation_steps:
                    self.current_colors[self.animation_steps[-1]] = 'red'
                self.status_label.config(text="Элемент не найден")
            self.draw_array(self.current_colors)
            self.comparisons_label.config(text=f"Сравнений: {self.animation_comparisons}")

    # ------------------------- Бенчмарк -------------------------
    def open_benchmark(self):
        #Открывает диалоговое окно для запуска бенчмарка
        BenchmarkDialog(self.root)

# ------------------------- Диалог бенчмарка -------------------------
class BenchmarkDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Бенчмарк алгоритмов поиска")
        self.geometry("500x400")
        self.results = None
        self.queue = queue.Queue()
        self.parent = parent

        # Параметры
        param_frame = tk.Frame(self)
        param_frame.pack(pady=10, padx=10, fill=tk.X)

        tk.Label(param_frame, text="Размеры массивов (через запятую):").grid(row=0, column=0, sticky='w')
        self.sizes_entry = tk.Entry(param_frame, width=40)
        self.sizes_entry.insert(0, "100,500,1000,5000,10000")
        self.sizes_entry.grid(row=0, column=1, padx=5)

        tk.Label(param_frame, text="Число испытаний для каждого размера:").grid(row=1, column=0, sticky='w', pady=5)
        self.trials_entry = tk.Entry(param_frame, width=10)
        self.trials_entry.insert(0, "50")
        self.trials_entry.grid(row=1, column=1, sticky='w', padx=5, pady=5)

        # Прогресс
        self.progress = ttk.Progressbar(self, mode='determinate', maximum=100)
        self.progress.pack(fill=tk.X, padx=10, pady=5)

        # Кнопки
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=5)
        self.run_btn = tk.Button(btn_frame, text="Запустить бенчмарк", command=self.start_benchmark)
        self.run_btn.pack(side=tk.LEFT, padx=5)
        self.export_btn = tk.Button(btn_frame, text="Экспорт в CSV", state=tk.DISABLED, command=self.export_csv)
        self.export_btn.pack(side=tk.LEFT, padx=5)

        # Область вывода результатов
        self.output_text = scrolledtext.ScrolledText(self, height=10, state=tk.DISABLED)
        self.output_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.process_queue()   # запуск опроса очереди из потока

    def process_queue(self):
        #Обрабатывает сообщения из очереди (вызывается в основном потоке)
        try:
            while True:
                msg = self.queue.get_nowait()
                if msg[0] == 'progress':
                    self.progress['value'] = msg[1]
                elif msg[0] == 'done':
                    self.results = msg[1]
                    self.show_results()
                    self.run_btn.config(state=tk.NORMAL)
        except queue.Empty:
            pass
        self.after_id = self.after(100, self.process_queue)

    def start_benchmark(self):
        #Запускает поток для выполнения бенчмарка
        sizes_str = self.sizes_entry.get().strip()
        if not sizes_str:
            return
        try:
            sizes = [int(s.strip()) for s in sizes_str.split(',') if s.strip()]
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный список размеров")
            return
        try:
            trials = int(self.trials_entry.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Введите целое число испытаний")
            return

        self.run_btn.config(state=tk.DISABLED)
        self.export_btn.config(state=tk.DISABLED)
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete('1.0', tk.END)
        self.output_text.insert(tk.END, "Бенчмарк запущен, ожидайте...\n")
        self.output_text.config(state=tk.DISABLED)
        self.progress['value'] = 0

        # Запуск в отдельном потоке
        thread = threading.Thread(target=self.run_benchmark, args=(sizes, trials), daemon=True)
        thread.start()

    def run_benchmark(self, sizes, trials):
        #Выполняет бенчмарк (в отдельном потоке), результаты через очередь
        algorithms = [
            ('Linear', linear_search),
            ('Binary', binary_search),
            ('Jump', jump_search)
        ]
        results = []
        total_steps = len(sizes)
        for i, size in enumerate(sizes):
            # генерация отсортированного массива
            arr = sorted(random.randint(1, 100000) for _ in range(size))
            for name, func in algorithms:
                total_comps = 0
                for _ in range(trials):
                    target = random.choice(arr)
                    _, comps, _ = func(arr, target)
                    total_comps += comps
                avg = total_comps / trials
                results.append({'Algorithm': name, 'ArraySize': size, 'AverageComparisons': avg})
            progress = int((i + 1) / total_steps * 100)
            self.queue.put(('progress', progress))
        self.queue.put(('done', results))

    def show_results(self):
        #Вывод результатов бенчмарка в текстовое поле
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete('1.0', tk.END)
        header = f"{'Алгоритм':<10} {'Размер':<10} {'Ср. сравнений':<15}\n"
        self.output_text.insert(tk.END, header)
        self.output_text.insert(tk.END, '-' * 40 + '\n')
        for r in self.results:
            line = f"{r['Algorithm']:<10} {r['ArraySize']:<10} {r['AverageComparisons']:<15.2f}\n"
            self.output_text.insert(tk.END, line)
        self.output_text.config(state=tk.DISABLED)
        self.export_btn.config(state=tk.NORMAL)

    def export_csv(self):
        #Сохранение результатов в CSV-файл
        if not self.results:
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not filepath:
            return
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['Algorithm', 'ArraySize', 'AverageComparisons'])
                writer.writeheader()
                writer.writerows(self.results)
            messagebox.showinfo("Успех", f"Результаты сохранены в {filepath}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить файл:\n{e}")

    def on_close(self):
        if self.after_id:
            self.after_cancel(self.after_id)
        self.destroy()

# ------------------------- Запуск приложения -------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = SearchApp(root)
    root.mainloop()