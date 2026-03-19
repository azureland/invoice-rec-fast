"""Tkinter GUI for fast local invoice extraction."""
import os
import sys
import time
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from ocr_extract import extract_text_from_pdf
from fields_extract import extract_fields
from excel_writer import write_to_excel


class InvoiceApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("发票信息提取工具")
        self.root.geometry("920x560")
        self.results = []
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")

        ttk.Button(top, text="选择发票文件夹", command=self._pick_folder).pack(side="left")
        self.folder_var = tk.StringVar(value="未选择文件夹")
        ttk.Label(top, textvariable=self.folder_var, foreground="gray").pack(side="left", padx=10)

        ttk.Button(top, text="导出 Excel", command=self._export_excel).pack(side="right")

        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100)
        self.progress.pack(fill="x", padx=10, pady=5)

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(self.root, textvariable=self.status_var, foreground="gray").pack(anchor="w", padx=12)

        columns = ("country", "date", "currency", "amount", "invoice_no", "invoice_period", "filename")
        headers = ("国家", "日期", "货币", "金额", "发票编号", "发票日期段", "文件名")

        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="browse")
        for col, header in zip(columns, headers):
            self.tree.heading(col, text=header)
            self.tree.column(col, width=120, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _pick_folder(self):
        folder = filedialog.askdirectory(title="选择包含 PDF 发票的文件夹")
        if not folder:
            return
        self.folder_var.set(folder)
        self._process(folder)

    def _process(self, folder: str):
        pdf_files = sorted(Path(folder).rglob("*.pdf")) + sorted(Path(folder).rglob("*.PDF"))
        pdf_files = list(dict.fromkeys(str(p) for p in pdf_files))

        if not pdf_files:
            messagebox.showwarning("提示", "该文件夹下没有 PDF 文件")
            return

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.results.clear()
        self.progress_var.set(0)

        total = len(pdf_files)
        t_start = time.time()

        def run():
            for i, pdf_path in enumerate(pdf_files):
                filename = os.path.basename(pdf_path)
                country = Path(pdf_path).parent.name  # Use parent folder name as country
                t0 = time.time()
                self.status_var.set(f"[{i + 1}/{total}] 正在处理: {filename}")
                self.root.update_idletasks()

                try:
                    text = extract_text_from_pdf(pdf_path, pages=1)
                    if not text.strip():
                        info = {"filename": filename, "country": country, "_error": "无文本"}
                    else:
                        info = extract_fields(text)
                        info["filename"] = filename
                        info["country"] = country
                except Exception as e:
                    info = {"filename": filename, "country": country, "_error": str(e)}

                elapsed = time.time() - t0
                self.results.append(info)

                self.tree.insert("", "end", values=(
                    info.get("country", ""),
                    info.get("date", ""),
                    info.get("currency", ""),
                    info.get("amount", ""),
                    info.get("invoice_no", ""),
                    info.get("invoice_period", ""),
                    info.get("filename", ""),
                ))
                self.tree.see(self.tree.get_children()[-1])

                self.progress_var.set((i + 1) / total * 100)
                elapsed_total = time.time() - t_start
                self.status_var.set(
                    f"[{i + 1}/{total}] {filename} · 本张 {elapsed:.2f}s · 累计 {elapsed_total:.1f}s"
                )

            success = sum(1 for r in self.results if "_error" not in r)
            elapsed_total = time.time() - t_start
            self.status_var.set(
                f"完成: {success}/{total} 成功 · 总耗时 {elapsed_total:.1f}s · 平均 {elapsed_total/total:.2f}s/张"
            )

        threading.Thread(target=run, daemon=True).start()

    def _export_excel(self):
        if not self.results:
            messagebox.showwarning("提示", "没有数据可导出，请先选择文件夹处理发票")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel 文件", "*.xlsx")],
            initialfile="invoice_summary.xlsx",
        )
        if not path:
            return

        try:
            write_to_excel(self.results, path)
            messagebox.showinfo("成功", f"已导出到:\n{path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败:\n{e}")


def main():
    root = tk.Tk()
    InvoiceApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
