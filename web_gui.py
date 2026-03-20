"""Web GUI for fast local OCR invoice extraction."""
import os
import json
import threading
import webbrowser
from pathlib import Path

from flask import Flask, render_template_string, request, jsonify, send_file
from ocr_extract import extract_text_from_pdf
from fields_extract import extract_fields
from excel_writer import write_to_excel

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024

UPLOAD_DIR = Path(__file__).parent / "_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

results = []

HTML = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>发票信息提取 (本地OCR)</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, "Microsoft YaHei", sans-serif; background: #f5f5f5; color: #333; }
.container { max-width: 1100px; margin: 0 auto; padding: 24px; }
h1 { font-size: 22px; margin-bottom: 6px; }
.sub { color: #888; font-size: 13px; margin-bottom: 20px; }
.card { background: #fff; border-radius: 10px; padding: 20px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
label { display: block; font-weight: 600; margin-bottom: 8px; }
input[type=file] { margin-bottom: 12px; }
.btn { padding: 10px 24px; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; font-weight: 600; }
.btn-primary { background: #4472C4; color: #fff; }
.btn-primary:hover { background: #365a9b; }
.btn-primary:disabled { background: #aaa; cursor: not-allowed; }
.btn-export { background: #2e7d32; color: #fff; }
.btn-export:hover { background: #1b5e20; }
.progress-bar { height: 6px; background: #e0e0e0; border-radius: 3px; overflow: hidden; margin: 10px 0; }
.progress-fill { height: 100%; background: #4472C4; transition: width .3s; }
#status { color: #666; font-size: 13px; margin: 6px 0; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th { background: #4472C4; color: #fff; padding: 10px 8px; text-align: center; font-weight: 500; }
td { padding: 8px; text-align: center; border-bottom: 1px solid #eee; }
tr:hover td { background: #f0f4fa; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
.badge-ok { background: #e8f5e9; color: #2e7d32; }
.badge-err { background: #ffebee; color: #c62828; }
#summary { font-size: 14px; color: #555; margin: 10px 0; }
.speed { color: #4472C4; font-weight: 600; }
</style>
</head>
<body>
<div class="container">
  <h1>发票信息提取工具</h1>
  <div class="sub">PyMuPDF + 正则提取 · 无需网络 · 无需 API · 秒级处理</div>

  <div class="card">
    <label>国家/地区（即发票所在文件夹名）</label>
    <input type="text" id="country" placeholder="如 USA, China, Germany" style="width:200px;padding:6px 10px;border:1px solid #ccc;border-radius:4px;margin-bottom:12px;">
    <label>选择 PDF 发票文件（支持多选）</label>
    <input type="file" id="files" accept=".pdf" multiple>
    <br>
    <button class="btn btn-primary" id="startBtn" onclick="startProcess()">开始提取</button>
    <div class="progress-bar"><div class="progress-fill" id="progressFill" style="width:0"></div></div>
    <div id="status">就绪</div>
  </div>

  <div class="card">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <span id="summary"></span>
      <div>
        <button class="btn btn-export" onclick="exportExcel()" style="display:none" id="exportBtn">导出 Excel</button>
      </div>
    </div>
    <table>
      <thead><tr>
        <th>国家</th><th>日期</th><th>货币</th><th>金额</th><th>发票编号</th><th>发票日期段</th><th>文件名</th><th>状态</th>
      </tr></thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
</div>

<script>
let data = [];

async function startProcess() {
  const input = document.getElementById('files');
  if (!input.files.length) return alert('请先选择 PDF 文件');

  const btn = document.getElementById('startBtn');
  btn.disabled = true;
  data = [];
  document.getElementById('tbody').innerHTML = '';
  document.getElementById('exportBtn').style.display = 'none';
  document.getElementById('progressFill').style.width = '0';

  const formData = new FormData();
  const country = document.getElementById('country').value.trim();
  formData.append('country', country);
  for (const f of input.files) formData.append('files', f);

  document.getElementById('status').textContent = '上传中...';

  const t0 = performance.now();
  const resp = await fetch('/process', { method: 'POST', body: formData });
  const result = await resp.json();
  const elapsed = ((performance.now() - t0) / 1000).toFixed(1);
  data = result.results || [];

  const tbody = document.getElementById('tbody');
  let ok = 0;
  for (const r of data) {
    const hasErr = r._error;
    if (!hasErr) ok++;
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${r.country||''}</td><td>${r.date||''}</td><td>${r.currency||''}</td>
      <td>${r.amount||''}</td><td>${r.invoice_no||''}</td><td>${r.invoice_period||''}</td>
      <td title="${r.filename||''}">${(r.filename||'').slice(0,30)}</td>
      <td>${hasErr ? '<span class="badge badge-err">失败</span>' : '<span class="badge badge-ok">成功</span>'}</td>`;
    tbody.appendChild(tr);
  }

  document.getElementById('progressFill').style.width = '100%';
  document.getElementById('status').innerHTML = `完成: ${ok}/${data.length} 成功 · 耗时 <span class="speed">${elapsed}s</span>`;
  document.getElementById('summary').textContent = `共 ${data.length} 条，成功 ${ok} 条`;
  document.getElementById('exportBtn').style.display = ok ? 'inline-block' : 'none';
  btn.disabled = false;
}

async function exportExcel() {
  const resp = await fetch('/export', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({results: data})
  });
  if (resp.ok) {
    const blob = await resp.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'invoice_summary.xlsx';
    a.click();
  }
}
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/process", methods=["POST"])
def process():
    files = request.files.getlist("files")
    country = request.form.get("country", "").strip()
    results_list = []

    for f in files:
        if not f.filename.lower().endswith(".pdf"):
            continue
        save_path = UPLOAD_DIR / f.filename
        f.save(save_path)

        try:
            text = extract_text_from_pdf(str(save_path), pages=1)
            if not text.strip():
                info = {"filename": f.filename, "country": country, "_error": "无文本"}
            else:
                info = extract_fields(text)
                info["filename"] = f.filename
                info["country"] = country
        except Exception as e:
            info = {"filename": f.filename, "country": country, "_error": str(e)}

        results_list.append(info)
        os.remove(save_path)

    global results
    results = results_list
    return jsonify({"results": results_list})


@app.route("/export", methods=["POST"])
def export():
    data = request.json.get("results", [])
    out_path = UPLOAD_DIR / "invoice_summary.xlsx"
    write_to_excel(data, str(out_path))
    return send_file(str(out_path), as_attachment=True, download_name="invoice_summary.xlsx")


def main():
    port = 8765
    url = f"http://127.0.0.1:{port}"
    print(f"发票提取工具已启动: {url}")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
