# 每週論文報告

## 每週更新：直接在 GitHub 上傳（新流程）

之後不用開 Codex，也不需新增週次資料夾。舊 HTML 報告保留；新 Word 報告轉成章節目錄與網頁正文，PDF 上傳則使用文件閱讀頁。

### 首次啟用（只做一次）

1. 將 `.github/workflows/publish-reports.yml`、`scripts/build_uploads.py`、`scripts/docx_article.py`、`scripts/test_uploads.py`、`scripts/requirements-uploads.txt`、`uploads/README.md` 及規則說明同步到 GitHub 的 `main`。本機既有但尚未提交的報告若也要公開，須一併確認其首頁、索引、報告頁與圖片完整同步。
2. 在儲存庫 **Settings → Pages → Build and deployment → Source** 選擇 **GitHub Actions**。
3. 到 **Actions → 匯入報告並發布網站 → Run workflow → main → Run workflow** 執行一次。若看不到工作流程，先確認步驟 1 已同步。
4. 等建置及部署成功後，使用部署結果的網址檢查舊報告；接著先上傳一份報告，檢查文件版面及手機閱讀。失敗時點紅色工作查看原因。

### 每週操作

1. 將定稿命名為 `20261129_Wi-Spatial.docx` 或 `20261129_drlFRA.pdf`。
2. 開啟 [GitHub 匯入資料夾](https://github.com/alex156291/paper-report-library/tree/main/uploads)，選 **Add file → Upload files**，拖入文件。
3. 提交變更到 `main`（若使用新分支，合併後才發布）。到 Actions 確認成功，再重新整理網站。

同名檔案覆寫即更新；同日期同標題只保留 PDF 或 Word 其中一份。不要刪除已處理文件，除非要將該報告從網站移除。完整規則見 [匯入說明](uploads/README.md)。不支援 `.doc`，請先另存 `.docx` 或 PDF。

Word 自動套用既有米白閱讀版型，支援「論文名稱／出處／年份」基本資料表與「項目／內容」章節表；文字、粗體、圖片及圖片公式直接轉成 HTML。一般 Word 依標題樣式建立目錄；沒有標題時顯示「報告正文」。PDF 上傳仍以 PDF 閱讀器呈現。

新流程不使用 AI，因此不會產生 AI 摘要或猜測標籤。原生 Word 公式與嵌入物件目前會停止建置並提示，請改成公式圖片或上傳 PDF。發布後仍須檢查圖表及公式。

公開儲存庫中的來源 Word/PDF 也會公開。現有被忽略的 `每週論文/` 不會被自動上傳。

### 本機驗證新流程

需 Python 3.12。Word 轉 HTML 使用 Mammoth 與 lxml，不需要 LibreOffice。

```powershell
python -m pip install -r scripts/requirements-uploads.txt
python -m unittest discover -s scripts -p 'test_uploads.py' -v
python scripts/build_uploads.py --output _site
```

直接開啟 `_site/index.html` 查看產物。重建時請指定另一個尚不存在的輸出路徑，例如 `--output ../report-preview-2`；程式不會自動刪除或覆寫既有輸出。舊預覽腳本預覽的是來源網站，不包含只在 `_site` 生成的新匯入頁面。

GitHub 會安裝轉換套件，檢查文件並建立發布產物；失敗不發布。GitHub 的建置結果不會自動寫回來源首頁，線上網站由 Actions 產物部署。此流程不使用 AI API。

參考：[GitHub Pages 自訂工作流程](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)、[LibreOffice 命令列轉換](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html)。

以整理日期分組的靜態報告網站。首頁讀取公開索引，報告頁可透過章節目錄直接跳轉。網站採米白背景、深灰文字，正文以 HTML 呈現，保留原報告圖表及公式。

## 本機預覽

也可從檔案總管直接雙擊 `index.html`，使用搜尋、主題篩選與報告頁。

在專案根目錄執行以下指令，需要 Node.js 18 或更新版本。

```powershell
node scripts/preview.mjs
```

瀏覽器開啟 [本機預覽](http://127.0.0.1:4173/)。如需指定其他連接埠，可執行 `node scripts/preview.mjs 4174`。以 Ctrl+C 停止前景預覽服務。

## 報告維護

- 定稿 PDF 與原始論文保留在 `每週論文/`。本機索引 `data/reports.json` 記錄對應檔名並由 Git 忽略。
- 建置腳本會將同一份公開索引寫入 `data/reports.public.json` 與 `index.html` 的 `report-index`，讓首頁直接從檔案開啟時也能搜尋。報告頁及圖像使用固定 ID 存放於 `reports/` 與 `assets/reports/`。
- 20261115 兩篇定稿使用 PDF 文字層重排正文。公式及圖像直接擷取，表格資料對照原頁重建。EdgeShard 的年份欄依定稿保留 2024。
- 新增週次前請依 `AGENTS.md` 檢查日期、標題與來源配對，並沿用同一組共用樣式和索引欄位。

## 重建 20261115 報告

以下指令使用安裝了 `pdfplumber`、`pypdfium2` 及 `Pillow` 的 Python 環境。

```powershell
python scripts/build-20261115.py
```

腳本沿用原頁 ID，更新這兩筆報告與公開索引。若定稿重新排版，先核對腳本中的章節位置與圖表配置。

## 20261115 版驗證紀錄

- 對照兩份定稿的 13 頁內容，保留 EdgeShard 的 8 個章節與 Selective Amnesia 的 6 個章節。PDF 公式及符號表以原頁擷取保留，檢查後的五張表格使用可選取文字與數值的 HTML 表格。
- 在 Edge 以 1280 px 與 390 px 檢查版面，驗證報告連結、全部目錄錨點、返回首頁、搜尋與標籤交集、無結果提示、清除條件、圖片載入，以及手機上的寬表格水平捲動。
- 以測試資料驗證跨年日期排序，並重跑本週轉換確認產出一致、網址穩定，索引仍各有一筆。
- 本機預覽使用公開索引，維護索引與來源 PDF 的請求回傳 404。

### 2026-11-20 複查

- 以定稿 PDF 的文字層逐字核對正文，排除排版空白；Selective Amnesia 第 1 頁的兩個文字公式另與原頁圖像核對。五張 HTML 表格核對表頭、數值及單位，其他圖表與公式逐一對照原頁擷取圖。
- 在 Edge 以 320 px、390 px 和 1280 px 實測。修正 EdgeShard 的 Fig. 7、Fig. 8 與 Selective Amnesia 的 Figure 1 超出手機欄寬的問題，複查時整張圖均可直接顯示，寬表格仍可水平捲動。
- 重新驗證 HTTP 與直接開啟 `index.html` 的入口，以及搜尋、篩選、14 個章節跳轉和返回首頁。重建兩次產出一致，四份來源 PDF 的雜湊一致。

## 20261120 定稿與驗證

執行 `python scripts/build-20261120.py` 可從本週定稿重建 VLM4TS 報告與首頁索引，使用與 20261115 相同的 Python 套件。報告撰寫者依定稿署名。論文作者欄位因定稿未列出而省略。

- 核對全部 8 頁。保留 6 個章節，重排文字逐行比對，數學混排區與圖表使用可點選放大的原頁擷取圖，並以原頁渲染比對像素。
- 連續重建後，頁面、索引、圖像與來源 PDF 的雜湊一致。
- 使用 Chrome 直接開啟首頁，在 320、390、1280 px 驗證日期排序、搜尋與標籤交集、無結果提示、清除條件、6 個章節跳轉、返回首頁、圖片載入及整頁寬度。另開啟兩份舊報告確認正文可讀取。
- 本次環境限制了回送位址的連線，HTTP 預覽未能端到端驗證。[首頁實測截圖](docs/checks/20261120-home.png)

## 20261122 定稿與驗證

執行 `python scripts/build-20261122.py` 可從本週定稿重建 GenAI DSM 報告與首頁索引，使用與 20261115 相同的 Python 套件。

- 依報告檔名收錄至 2026 年 11 月 22 日，核對定稿與原始論文的完整標題。論文基本資料取自定稿。
- 核對全部 11 頁的文字及 6 個章節，22 個圖表與公式擷取區塊逐一與原頁比對。重建後兩份來源 PDF、頁面、圖片及索引的雜湊一致。
- 在 Edge 以 HTTP 和直接開啟 `index.html` 的方式驗證四篇報告、日期排序、搜尋與標籤交集、無結果提示、清除條件、6 個章節跳轉及返回首頁。新報告於 320 px 和 390 px 寬度下沒有整頁溢出，舊報告頁可開啟。[首頁實測截圖](docs/checks/20261122-home.png)
