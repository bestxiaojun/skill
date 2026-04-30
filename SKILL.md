---
name: zhipu-draw
description: 调用智谱 CogView-3-Flash 免费绘图，自动去水印+底部白边
---

# 智谱绘图

调用智谱 CogView-3-Flash API 生成图片，自动去水印 + 底部 20% 白边。

## 用法

先设置 API Key：

```bash
export ZHIPU_API_KEY="你的智谱API密钥"
```

然后：

```bash
python ~/wechat-auto-reply/zhipu_draw.py "<提示词>"
```

图片保存到 `~/wechat-auto-reply/` 目录。

## 示例

```bash
python ~/wechat-auto-reply/zhipu_draw.py "一只可爱的猫"
python ~/wechat-auto-reply/zhipu_draw.py "山水画"
```
