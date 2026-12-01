# How to sign up for and pay for these voices (2026-11-29, written from the official docs; prices are as shown on the official pages at that time)

All 21 voices in the catalog are original vendor voices, called through each vendor's official API. **Everyone uses their own key**: keep it on your own computer, never in the repository or a chat; the program reads it without printing it.
You can render without a key; you just get a local voice (the free route is in `local-open-voice.md` in the same folder), not these original voices.

**The simplest route**: sign up for the Volcano Engine new-version voices (section 1 below, four steps), write one key into one file, then:

```
.venv/bin/python tools/voices.py use 解说小明     # 以后出片都用它
```

(解说小明 is "Narrator Xiaoming"; the comment means "use it for every video from now on".) After that, render as usual; nothing else to set up. A hot-topic video is about 300 characters, about 0.1 yuan; the 20,000 characters given in the trial are enough for over sixty videos. If you do not want to pay, choose one of the three Microsoft voices; the free tier is 500,000 characters a month.

## First, what it costs

| Kind | Which voices in the catalog | Cost |
|---|---|---|
| Volcano Engine new-version voices | 直率英子 (Frank Yingzi), 猴哥 (Brother Monkey), 熊二 (Xiong Er), 悬疑解说 (suspense narrator), 解说小明 | No charge for the voice itself. Billed per character at 3 yuan per 10,000 characters (1 Chinese character counts as 1); a 100,000-character pack is 28 yuan. A hot-topic video is about 300 characters, about 0.1 yuan. The trial gives 20,000 characters, valid for six months |
| Volcano Engine old-version voices, given free by the vendor | 沉稳解说 (calm narrator), 娱乐扒妹 (gossip girl), 阳光男生 (sunny guy), 东北老铁 (Northeastern buddy), 通用男声 (general male voice), 知识讲解 (knowledge explainer) | No charge for the voice itself (except for 通用男声, you must first order the voice in the console, paying 0 yuan). Billed per call at 5.5 yuan per 1,000 calls; one sentence is one call, at most about 300 Chinese characters per call. A video of a dozen or so sentences costs about 0.1 yuan. The trial gives 20,000 calls, valid for six months |
| Volcano Engine old-version voices, not on the free list | 解说小帅 (Narrator Xiaoshuai), 磁性男声 (magnetic male voice), 译制片男 (dubbed-film male), 新闻男声 (news male voice), 沉稳解说男 (calm male narrator), 活力解说男 (energetic male narrator), 网文解说 (web-novel narrator) | **During the trial (six months, 20,000 calls) you can use every voice directly**; after switching to the paid plan these must be bought separately. The official price list says "付费精品音库 1000 元/音色/月" (premium paid voice library, 1000 yuan per voice per month), plus the per-call fee above. Which ones count as free is whatever the console shows |
| Microsoft | 云希 (Yunxi), 云健 (Yunjian), 云扬 (Yunyang) | Free tier of 500,000 characters a month (about 1,600 videos). Beyond that, billed per character; see Microsoft's official pricing page |

To save money: if you want to use a voice long-term without a monthly voice fee, choose one of the first two kinds or Microsoft. For voices like 解说小帅, use the trial first and decide whether to buy before it ends.

## How to sign up for Volcano Engine (new-version voices, one key)

1. Register and sign in to Volcano Engine at https://console.volcengine.com and complete real-name verification as prompted.
2. Open the 「豆包语音」 (Doubao Speech) console at https://console.volcengine.com/speech/new/overview, and in 「开通管理」 (service activation) enable 「豆包语音合成模型 2.0」 (Doubao speech synthesis model 2.0) (click trial first to get free quota).
3. In 「API Key 管理」 (API Key management) on the left, create an API Key.
4. On your own computer create the file `~/.config/vidfactory/volc_tts.env` and write one line: `VOLC_TTS_API_KEY=<your value>`

## Volcano Engine old-version voices (IDs starting with BV) need two more steps

1. In 「开通管理」 in the same console, under the small-model services, enable 「语音合成」 (speech synthesis) (click trial first: 20,000 calls, six months; during the trial every voice can be called).
2. Get this app's APP ID and Access Token, and add two lines to the file above: `VOLC_TTS_APP_ID=<your value>`, `VOLC_TTS_ACCESS_KEY=<your value>`
3. After switching to the paid plan, order each voice you want in the console (free voices cost 0 yuan; voices not on the free list are paid as in the table above). Without an order you get `access denied`.

## How to sign up for Microsoft

1. Register for Azure at https://portal.azure.com and create a Speech service resource; choose the free F0 pricing tier.
2. The resource's Keys and Endpoint page has the key and the region (such as `eastasia`).
3. On your own computer create the file `~/.config/vidfactory/azure_tts.env` and write two lines: `AZURE_TTS_KEY=<your value>`, `AZURE_TTS_REGION=<your region>`

## After the key is in place

```
.venv/bin/python tools/voices.py list            # 「能用 / 缺钥匙」会变
.venv/bin/python tools/voices.py try 解说小帅     # 真读三句听听
.venv/bin/python tools/voices.py use 解说小帅     # 以后出片都用它
```

(The comments mean: the status changes between 「能用」 (usable) and 「缺钥匙」 (missing key); read three real lines to listen; use it for every video from now on.)

## Sources

- Volcano Engine model prices: https://www.volcengine.com/docs/6561/1359370 (2026-11-23 version)
- Volcano Engine billing overview (trial quota; "试用阶段可调用全部音色，服务开通后音色需要下单购买" (during the trial all voices can be called; after activation, voices must be ordered)): https://www.volcengine.com/docs/6561/1359369
- Volcano Engine small-model voice list (the list of "免费提供 21 款音色" (21 voices provided free)): https://www.volcengine.com/docs/6561/97465
- Volcano Engine new console quick start, console FAQ: https://www.volcengine.com/docs/6561/2119699 , https://www.volcengine.com/docs/6561/196768
- Old API and parameters ("标注免费的音色除 BV001、BV002 外需要在控制台下单，支付 0 元" (voices marked free, except BV001 and BV002, must be ordered in the console at 0 yuan)): https://www.volcengine.com/docs/6561/79820 , https://www.volcengine.com/docs/6561/79823
- Microsoft Speech service pricing page (free tier, Neural, 500,000 characters a month): https://azure.microsoft.com/pricing/details/cognitive-services/speech-services/

Not verified: all of the above is written from the official docs, and **nobody has actually gone through the sign-up**. The names of console buttons, and how "voices not on the free list" are actually priced, are whatever you see after signing in.
