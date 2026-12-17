# Touch Grass｜摸摸草

UNO Q 負責花園計時、LED 矩陣和網頁儀表板，電腦負責攝影機與姿勢偵測。

## 啟動 App

1. 將電腦與 UNO Q 連到同一個區域網路，在 Arduino App Lab 開啟本 App，按 **Run**。
2. 在 Python 執行記錄找到 `Pairing PIN (valid 5 minutes)`。記下後面的 6 位數配對碼。
3. 在電腦的 Touch Grass 專案根目錄執行下方指令。把 IP 換成你的 UNO Q IP。macOS／Linux 請用 `python3`。

```sh
python -m pip install -r pc/requirements.txt
python pc/image.py --board 192.168.1.100 --calibrate
```

4. 在終端機輸入配對碼並完成校準。打開 `http://192.168.1.100:8791` 看花園。要看即時畫面時，按 **攝影機**，用同一組配對碼開啟預覽。

配對碼有效 5 分鐘。若過期或輸錯 5 次，請在 App Lab 按 **Stop → Run** 取得新碼，再重新連線。電腦端按 **Ctrl+C** 可停止偵測。

## 調整花園

編輯 `python/config.json` 可調整花園目標、離座寬限時間和經驗值扣除速度。前端檔案在 `python/public/`，請保留 `index.html`、`tailwind.css` 和 `ui/`。

完整安裝方式、操作說明及技術架構請看 Touch Grass 專案根目錄的 README。
