#!/usr/bin/env python3
"""调用智谱 CogView-3-Flash 免费绘图 + 自动去水印"""
import sys, json, requests, os
from datetime import datetime
from PIL import Image
from io import BytesIO
import numpy as np
import cv2
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

API_KEY = os.environ.get("ZHIPU_API_KEY")
if not API_KEY:
    print("[!] 请设置环境变量 ZHIPU_API_KEY")
    print("    export ZHIPU_API_KEY='你的智谱API密钥'")
    sys.exit(1)
BASE_URL = "https://open.bigmodel.cn/api/paas/v4"


def remove_watermark(img):
    """去除右下角半透明 AI 水印文字"""
    arr = np.array(img)
    h, w = arr.shape[:2]
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

    # 水印在右下角区域
    roi_x, roi_y = int(w * 0.78), int(h * 0.9)
    roi_w, roi_h = int(w * 0.2), int(h * 0.1)
    roi = gray[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]

    # 高频增强：原图 - 高斯模糊，凸显半透明水印
    blurred = cv2.GaussianBlur(roi, (15, 15), 0)
    highpass = cv2.subtract(blurred, roi)  # 暗文字在亮背景上

    # 多阈值融合，提高召回
    _, t1 = cv2.threshold(highpass, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    t2 = cv2.adaptiveThreshold(roi, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY_INV, 15, 5)
    combined = cv2.bitwise_or(t1, t2)

    # 形态学清理
    kernel = np.ones((2, 2), np.uint8)
    cleaned = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    mask = np.zeros(gray.shape, dtype=np.uint8)
    found = False
    for cnt in contours:
        x, y, cw, ch = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)
        if area < 15 or area > 3000:
            continue
        aspect = cw / max(ch, 1)
        if aspect > 6:
            continue
        # 膨胀每个水印区域
        cv2.rectangle(mask, (roi_x + x - 5, roi_y + y - 5),
                      (roi_x + x + cw + 5, roi_y + y + ch + 5), 255, -1)
        found = True

    if not found:
        return img

    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
    result = cv2.inpaint(arr, mask, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(result)


def draw(prompt, save_dir=None):
    if save_dir is None:
        save_dir = os.path.expanduser("~/wechat-auto-reply")
    os.makedirs(save_dir, exist_ok=True)

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    data = {
        "model": "cogview-3-flash",
        "prompt": prompt,
    }

    resp = requests.post(f"{BASE_URL}/images/generations", headers=headers, json=data, timeout=120)
    resp.raise_for_status()
    result = resp.json()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    urls = []
    for i, item in enumerate(result.get("data", [])):
        url = item.get("url")
        if url:
            img_data = requests.get(url, timeout=30).content
            img = Image.open(BytesIO(img_data)).convert("RGB")
            # 去水印
            img = remove_watermark(img)
            # 底部扩展 20% 白边
            w, h = img.size
            pad_h = int(h * 0.2)
            padded = Image.new("RGB", (w, h + pad_h), (255, 255, 255))
            padded.paste(img, (0, 0))
            fname = f"zhipu_draw_{ts}_{i}.png"
            fpath = os.path.join(save_dir, fname)
            padded.save(fpath)
            urls.append(fpath)
            print(f"[✓] 已保存: {fpath}")

    if not urls:
        print(f"[!] 返回数据: {json.dumps(result, ensure_ascii=False, indent=2)[:500]}")
    return urls


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python zhipu_draw.py <绘图提示词>")
        sys.exit(1)
    prompt = " ".join(sys.argv[1:])
    print(f"[绘图] {prompt}")
    draw(prompt)
