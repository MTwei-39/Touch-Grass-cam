# Touch Grass｜摸摸草

用電腦攝影機偵測坐姿，讓 Arduino UNO Q 上的花園隨坐姿時間成長。打開繁體中文儀表板，就能看到樹木動畫、目前經驗值、下一個目標、生長進度，也可以配對查看即時攝影機畫面。連續坐滿一小時後，花園會開始提醒你起身休息。

## 快速開始

### 1. 準備設備與電腦環境

- Arduino UNO Q，已在 Arduino App Lab 完成初始設定。
- 一台裝有 64 位元 Python 的電腦，建議使用 Python 3.12 或 3.13，並準備內建或 USB 攝影機。
- 電腦和 UNO Q 連到同一個信任的區域網路。第一次安裝 Python 套件及下載姿勢模型時，電腦需要能連上網際網路。

在包含 `pc/`、`arduino/` 和 `frontend/` 的**專案根目錄**開啟終端機。

**Windows PowerShell**

```powershell
python --version
python -m pip install -r pc/requirements.txt
```

**macOS／Linux**

```sh
python3 --version
python3 -m pip install -r pc/requirements.txt
```

請用同一套 Python 安裝套件和執行程式。若 Windows 找不到 `python`，請確認 Python 的安裝目錄已加入 `PATH`。若 Linux 的系統 Python 禁止用 pip 安裝套件，請改用自行安裝、允許安裝套件的 Python。各平台提供的安裝套件可在 PyPI 查詢。[MediaPipe](https://pypi.org/project/mediapipe/0.10.35/#files) · [OpenCV](https://pypi.org/project/opencv-contrib-python/5.1.0.95/#files)

### 2. 將 App 載入 Arduino UNO Q

1. 開啟 Arduino App Lab，選擇你的 UNO Q。
2. 首次匯入時，將本專案的 `arduino/` 資料夾壓成 ZIP，保留 App 的資料夾結構。`app.yaml`、`python/` 和 `sketch/` 都要位在同一個 App 根目錄。Windows 可在專案根目錄執行下方指令。
3. 在 App Lab 選擇 **Apps → + → Import or install App**，選取 ZIP。已經匯入最新版的話，直接從 Apps 開啟它。[Arduino App Lab 匯入說明](https://docs.arduino.cc/software/app-lab/apps/manage-apps/)
4. 找到 UNO Q 的區域網路 IP。也可以在 UNO Q 的 Linux 終端機執行 `hostname -I` 查詢。[UNO Q 網路連線說明](https://docs.arduino.cc/tutorials/uno-q/ssh/)
5. 按 **Run**，從 **Python** 執行記錄找到 `Pairing PIN (valid 5 minutes)` 後面的 6 位數配對碼。

```powershell
Compress-Archive -LiteralPath .\arduino -DestinationPath .\Touch-Grass-App.zip
```

部署時，`arduino/python/public/` 要包含 `index.html`、`tailwind.css` 和 `ui/`。舊版 Next.js 產生的 `_next/` 不需部署。電腦端的 `pc/` 和編譯樣式用的 `frontend/` 留在電腦上。

### 3. 啟動姿勢偵測與即時預覽

以下以 `192.168.1.100` 為例。請換成第 2 步查到的 UNO Q IP。

**Windows PowerShell**

```powershell
python pc/image.py --board 192.168.1.100 --calibrate
```

**macOS／Linux**

```sh
python3 pc/image.py --board 192.168.1.100 --calibrate
```

1. 在終端機輸入 App Lab 顯示的配對碼。開頭為 `0` 也要輸入。輸入時終端機不會顯示字元。
2. 第一次使用時，程式會下載並驗證 MediaPipe Pose Landmarker Lite 模型。校準時請坐在平常的位置，讓鼻子和雙肩清楚入鏡，等程式取得 20 筆有效樣本。[Pose Landmarker 模型說明](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)
3. 在瀏覽器開啟 `http://192.168.1.100:8791`。要看即時畫面時，按 **攝影機**，再輸入同一組配對碼並按 **開啟預覽**。只看花園與進度時，直接開啟網頁即可。
4. 讓電腦端程式繼續執行。要停止偵測及釋放攝影機，請回到終端機按 **Ctrl+C**。

同一個機位下次可省略 `--calibrate`。更換位置或角度時，請重新校準。若要用第二支攝影機，可加上 `--camera 1`。

### 配對碼有效期限

配對碼從 App 啟動起有效 **5 分鐘**。電腦傳送姿勢和瀏覽器預覽各需配對一次。配對完成後可以繼續使用。若配對碼過期、輸錯 5 次，或重整頁面後要重新配對而舊碼已過期，請先停止電腦端程式，再到 App Lab 按 **Stop → Run** 取得新碼。

## 花園怎麼玩

| 狀態 | 預設行為 |
| --- | --- |
| 坐著 | 每秒累積 1 點經驗值，依進度長到下一個階段。坐著揮手仍可生長。 |
| 站著 | 暫停累積，保留目前經驗值。 |
| 離座 | 前 5 分鐘保留經驗值，之後每秒扣 2 點，最低扣到 0。 |
| 姿勢不明或電腦中斷回報 | 暫停生長與扣分。 |
| 達到花園目標 | 預設累積 86,400 點時，樹木完成生長，UNO Q 的 LED 矩陣切換為禮物圖案。 |

**久坐提醒**使用獨立的連續坐姿計時。每坐滿一小時，儀表板會顯示新的起身提醒。站起、離座、姿勢不明或訊號中斷就重新計時。連續坐姿達到 24 小時會顯示「恭喜解鎖獎勵！」，按 **領取獎勵** 會開啟 YouTube 影片。這項獎勵保留到 App 重啟。花園經驗值另外儲存在 UNO Q，可在重啟後接續。

## 用到的技術

```mermaid
flowchart LR
    CAM["電腦攝影機"] --> PC["Python、OpenCV、MediaPipe<br/>擷取影像與判斷姿勢"]
    PC -->|"姿勢 JSON／預覽開啟時傳送 JPEG"| SERVER["UNO Q Linux<br/>Python HTTP 伺服器"]
    SERVER <-->|"Arduino Bridge"| MCU["UNO Q 微控制器<br/>C++ 花園計時與 LED 矩陣"]
    SERVER -->|"網頁、JSON、JPEG"| UI["瀏覽器<br/>HTML、JavaScript、Tailwind CSS、SVG"]
```

| 部分 | 技術與用途 |
| --- | --- |
| 電腦端 | **Python** 執行偵測及傳送程式，**OpenCV** 讀取攝影機並編碼 JPEG，**MediaPipe Pose Landmarker Lite** 提供關節座標。 |
| 姿勢判斷 | 肩、髖、膝清楚入鏡時用關節角度判斷。膝部未入鏡時可用校準儲存的肩膀位置及肩寬估算。 |
| UNO Q | Linux 端使用 **Python** 提供 HTTP API、配對、JPEG 預覽、久坐提醒與存檔。微控制器端使用 **Arduino C++** 計算花園進度及更新 LED 矩陣。兩邊透過 **Arduino Bridge** 交換資料。[Arduino App 架構](https://docs.arduino.cc/software/app-lab/apps/about-apps/) |
| 介面 | **HTML、原生 JavaScript 模組、Tailwind CSS v4 和自訂 CSS**。樹木由程式繪製為 **SVG**，以 CSS 製作搖曳和落葉動畫。 |

姿勢推論在電腦執行。使用 `image.py` 時，只有開啟並配對的預覽會向 UNO Q 請求即時 JPEG。它只短暫保留最新一張影像，不寫成影片。連線使用區域網路 HTTP，請在信任的網路上使用。

## 其他啟動方式

先在 App Lab 啟動應用程式。下列指令也從專案根目錄執行。macOS／Linux 請用 `python3`。

**只回報姿勢，不傳送預覽**

```powershell
python pc/sender.py --board 192.168.1.100 --camera 0 --calibrate
```

**沒有攝影機時，模擬坐姿驗證花園會生長**

```powershell
python pc/sender.py --board 192.168.1.100 --simulate sitting
```

**單獨測試電腦端偵測**

```powershell
python pc/track.py --calibrate
```

開啟 `http://127.0.0.1:8767/state` 查看本機姿勢 JSON。若要由這個模式回報給 UNO Q，可在另一個終端機執行 `python pc/sender.py --board 192.168.1.100`，省略 `--camera`。同一支攝影機請一次交給一個程式使用。

## 設定與開發

| 路徑 | 用途 |
| --- | --- |
| [arduino/app.yaml](arduino/app.yaml) | App Lab 專案設定與 HTTP 連接埠 |
| [arduino/sketch/](arduino/sketch/) | Arduino C++ 花園邏輯和 LED 矩陣 |
| [arduino/python/](arduino/python/) | UNO Q 的 Python 服務與靜態網頁 |
| [arduino/python/public/ui/](arduino/python/public/ui/) | 導覽列、樹木、進度、攝影機和提醒元件，每個元件一個檔案 |
| [pc/](pc/) | 攝影機擷取、姿勢辨識、狀態傳送與本機偵測 API |
| [frontend/](frontend/) | Tailwind CSS v4 的建置設定 |

在 [config.json](arduino/python/config.json) 中可調整 `goal_seconds`（花園完成所需經驗值對應的秒數）、`away_grace_seconds`（離座寬限秒數）及 `decay_per_second`（每秒扣除的經驗值），儲存後重新啟動 App。更改花園目標後，與新目標不符的舊存檔不會載入。每小時提醒和 24 小時獎勵的門檻獨立於這份設定。

App 隨附編譯好的 CSS，平常啟動不需要 Node.js。若修改 HTML 或 JavaScript 裡的 Tailwind 類別，在電腦重建後一併部署新的 `arduino/python/public/tailwind.css`。[Tailwind CLI 文件](https://tailwindcss.com/docs/installation/tailwind-cli)

```sh
cd frontend
npm install
npm run build
```

若 PowerShell 無法執行 `npm.ps1`，可將上述兩行 `npm` 指令中的 `npm` 換成 `npm.cmd`。

在專案根目錄執行自動測試。macOS／Linux 請用 `python3`。測試涵蓋靜態資源、配對與 JPEG 傳送、坐姿中斷，以及模擬 24 小時的提醒與獎勵流程。

```powershell
python -m unittest discover -s arduino/python -v
```

## 常見問題

| 問題 | 檢查方式 |
| --- | --- |
| PowerShell 找不到 `python` 或開啟 Microsoft Store | 將實際的 Python 安裝目錄加入 `PATH`，再開啟新的 PowerShell。也可用 `& 'C:\實際安裝目錄\python.exe'` 取代指令開頭的 `python`。 |
| 打不開儀表板 | 確認 App Lab 正在執行、電腦和 UNO Q 位於同一個區域網路，網址使用 UNO Q 的 IP 與 `:8791`。 |
| 頁面顯示「等待電腦連線」 | 確認 `image.py` 或 `sender.py` 已成功配對，且終端機仍在執行。若重啟了 App，需用新碼重新啟動電腦端連線。 |
| 看不到攝影機畫面 | 確認執行的是 `image.py`，瀏覽器已開啟攝影機預覽並完成配對，且電腦已允許 Python 使用攝影機。 |
| 姿勢一直不明或坐姿誤判 | 調整光線並保持一人入鏡。優先讓肩、髖、膝入鏡。使用筆電鏡頭時，固定鏡頭後用 `--calibrate` 重新校準。 |
| 已停用攝影機預覽，鏡頭仍開著 | 預覽關閉後停止傳送 JPEG，電腦仍會使用鏡頭偵測姿勢。按 **Ctrl+C** 停止電腦端程式即可釋放鏡頭。 |

第三方授權資訊請見 [THIRD-PARTY-LICENSES.txt](arduino/THIRD-PARTY-LICENSES.txt)。
