# 海运邮件示例

本文件包含各类海运邮件的典型样本，用于提高提取准确率。每个示例包含原始邮件和预期提取结果。

---

## 示例 1: 订舱确认 (booking_confirmation) — 英文 COSCO

```
发件人: booking@cosco.com
主题: Booking Confirmation - BK20260511001

Dear Sir/Madam,

We are pleased to confirm your booking as follows:

Booking No: BK20260511001
Vessel: COSCO SHIPPING STAR
Voyage: 023E
Port of Loading: Shanghai
Port of Discharge: Rotterdam
ETD: 2026-05-15
ETA: 2026-05-28
Carrier: COSCO

Containers:
- CSLU1234567 (40HC)
- CSLU7654321 (20GP)

Please confirm receipt of this booking.

Best regards,
COSCO Shipping
```

**预期提取结果**:
```json
{
  "type": "booking_confirmation",
  "vessel": "COSCO SHIPPING STAR",
  "voyage": "023E",
  "etd": "2026-05-15",
  "eta": "2026-05-28",
  "pol": "Shanghai",
  "pod": "Rotterdam",
  "containers": ["CSLU1234567", "CSLU7654321"],
  "carrier": "COSCO",
  "booking_no": "BK20260511001"
}
```

---

## 示例 2: 到货通知 (arrival_notice) — 英文 Maersk

```
发件人: operations@maersk.com
主题: Arrival Notice - MSC GUAYMUS 045W

Dear Customer,

This is to notify you that your shipment is arriving:

Vessel: MSC GUAYMUS
Voyage: 045W
Port of Discharge: Hamburg
ETA: 2026-06-02
Carrier: Maersk

Container Numbers:
- MSKU9876543
- MSKU1357924

Please arrange for cargo pickup and customs clearance.

Maersk Line Operations
```

**预期提取结果**:
```json
{
  "type": "arrival_notice",
  "vessel": "MSC GUAYMUS",
  "voyage": "045W",
  "etd": null,
  "eta": "2026-06-02",
  "pol": null,
  "pod": "Hamburg",
  "containers": ["MSKU9876543", "MSKU1357924"],
  "carrier": "Maersk",
  "booking_no": null
}
```

---

## 示例 3: 提单 (bill_of_lading) — 英文 MSC

```
发件人: docs@msc.com
主题: Bill of Lading - MSCU20260515001

Dear Valued Customer,

Please find below your Bill of Lading details:

B/L No: MSCU20260515001
Vessel: MSC GULSUN
Voyage: 052W
Port of Loading: Ningbo
Port of Discharge: Felixstowe
ETD: 2026-05-20
ETA: 2026-06-15

Container:
- MSCU5566778

Shipper: ABC Trading Co., Ltd
Consignee: XYZ Import GmbH

MSC Mediterranean Shipping Company
```

**预期提取结果**:
```json
{
  "type": "bill_of_lading",
  "vessel": "MSC GULSUN",
  "voyage": "052W",
  "etd": "2026-05-20",
  "eta": "2026-06-15",
  "pol": "Ningbo",
  "pod": "Felixstowe",
  "containers": ["MSCU5566778"],
  "carrier": "MSC",
  "booking_no": "MSCU20260515001"
}
```

---

## 示例 4: 运价报价 (rate_quote) — 英文 Evergreen

```
发件人: rates@evergreen.com
主题: Rate Quote - Shanghai to Los Angeles

Dear Customer,

Please find our rate quotation below:

Origin: Shanghai
Destination: Los Angeles
Carrier: Evergreen
Rate: USD 1,850/40HC
Validity: 2026-05-01 to 2026-05-31
Transit Time: 14 days

Equipment Availability: Space available

Evergreen Marine Corporation
```

**预期提取结果**:
```json
{
  "type": "rate_quote",
  "vessel": null,
  "voyage": null,
  "etd": null,
  "eta": null,
  "pol": "Shanghai",
  "pod": "Los Angeles",
  "containers": [],
  "carrier": "Evergreen",
  "booking_no": null
}
```

---

## 示例 5: 订舱确认 (booking_confirmation) — 中文 中远海运

```
发件人: booking@coscoshipping.com
主题: 订舱确认 - BK20260512888

尊敬的客户，

感谢您的订舱，我们已确认以下订舱信息：

订舱号: BK20260512888
船名: 中远海运宇宙
航次: 026W
装货港: 上海
卸货港: 汉堡
预计开船: 2026-05-18
预计到港: 2026-06-15
船公司: 中远海运

集装箱:
- CSNU8765432 (40HC)
- CSNU2345678 (40HC)
- CSNU9876543 (20GP)

请确认收到此订舱确认书。

中远海运客服
```

**预期提取结果**:
```json
{
  "type": "booking_confirmation",
  "vessel": "中远海运宇宙",
  "voyage": "026W",
  "etd": "2026-05-18",
  "eta": "2026-06-15",
  "pol": "上海",
  "pod": "汉堡",
  "containers": ["CSNU8765432", "CSNU2345678", "CSNU9876543"],
  "carrier": "中远海运",
  "booking_no": "BK20260512888"
}
```

---

## 示例 6: 到港通知 (arrival_notice) — 中文 阳明海运

```
发件人: arrival@yangming.com
主题: 到港通知 - YM UNIFORM V.108E

尊敬的收货人，

您的货物已到达目的港，请安排提货：

船名: YM UNIFORM
航次: 108E
卸货港: 青岛
预计到港: 2026-06-08
船公司: 阳明海运

集装箱号码:
YMLU3456789 (40HC)
YMLU6543210 (40HC)

请于到港后5个工作日内完成提货，否则将产生滞港费。

阳明海运（中国）有限公司
```

**预期提取结果**:
```json
{
  "type": "arrival_notice",
  "vessel": "YM UNIFORM",
  "voyage": "108E",
  "etd": null,
  "eta": "2026-06-08",
  "pol": null,
  "pod": "青岛",
  "containers": ["YMLU3456789", "YMLU6543210"],
  "carrier": "阳明海运",
  "booking_no": null
}
```

---

## 示例 7: 提单 (bill_of_lading) — 中英文混合 CMA CGM

```
发件人: blteam@cma-cgm.com
主题: Original B/L Issued - CMDU5566778901

Dear Customer / 尊敬的客户,

Your original Bill of Lading / 提单 has been issued:

B/L No: CMDU5566778901
Vessel / 船名: CMA CGM MARCO POLO
Voyage / 航次: FE4-125W
Port of Loading / 装货港: 宁波 (Ningbo)
Port of Discharge / 卸货港: Antwerp
ETD / 预计开船: 2026-05-22
ETA / 预计到港: 2026-06-20

Containers / 集装箱:
CMAU4567890 (40HC) - Seal: CN123456
CMAU9876501 (40HC) - Seal: CN789012

Shipper / 发货人: 宁波贸易有限公司
Consignee / 收货人: European Import B.V.

CMA CGM China
```

**预期提取结果**:
```json
{
  "type": "bill_of_lading",
  "vessel": "CMA CGM MARCO POLO",
  "voyage": "FE4-125W",
  "etd": "2026-05-22",
  "eta": "2026-06-20",
  "pol": "Ningbo",
  "pod": "Antwerp",
  "containers": ["CMAU4567890", "CMAU9876501"],
  "carrier": "CMA CGM",
  "booking_no": "CMDU5566778901"
}
```

---

## 示例 8: 运价报价 (rate_quote) — 中文 东方海外

```
发件人: sales@oocl.com
主题: 运价报价单 - 上海至鹿特丹

您好，

感谢您向我司询价，以下是我们的最新报价：

起运港: 上海 (CNSHA)
目的港: 鹿特丹 (NLRTM)
船公司: 东方海外
有效期: 2026-05-01 至 2026-05-31

运价明细:
- 20GP: USD 850/箱
- 40HC: USD 1,600/箱

包含费用: 基本海运费
不含费用: 目的港本地费用 (THC, B/L Fee)
舱位: 充足
航行时间: 约28天

东方海外货柜航运（上海）有限公司
```

**预期提取结果**:
```json
{
  "type": "rate_quote",
  "vessel": null,
  "voyage": null,
  "etd": null,
  "eta": null,
  "pol": "上海",
  "pod": "鹿特丹",
  "containers": [],
  "carrier": "东方海外",
  "booking_no": null
}
```

---

## 示例 9: 到港通知 (arrival_notice) — 英文 ONE

```
发件人: no-reply@one-line.com
主题: Arrival Notice - ONE HAVEN V.062W

Dear Valued Customer,

Please be informed that the vessel carrying your shipment will arrive at the port of discharge.

Vessel: ONE HAVEN
Voyage: 062W
Port of Discharge: Kaohsiung
ETA: 2026-06-05
Carrier: Ocean Network Express (ONE)

Container Details:
ONEU1234567 (40HC) - Weight: 22,500 KGS
ONEU7654321 (20GP) - Weight: 18,200 KGS
ONEU9876543 (40HC) - Weight: 24,100 KGS

Please ensure customs declaration and terminal booking are arranged 48 hours prior to vessel arrival.

Ocean Network Express (ONE)
Customer Service
```

**预期提取结果**:
```json
{
  "type": "arrival_notice",
  "vessel": "ONE HAVEN",
  "voyage": "062W",
  "etd": null,
  "eta": "2026-06-05",
  "pol": null,
  "pod": "Kaohsiung",
  "containers": ["ONEU1234567", "ONEU7654321", "ONEU9876543"],
  "carrier": "Ocean Network Express",
  "booking_no": null
}
```

---

## 示例 10: 订舱确认 (booking_confirmation) — 英文 Hapag-Lloyd

```
发件人: bookingconfirmation@hlag.com
主题: Booking Confirmation No. HL20260510999

Dear Customer,

Thank you for choosing Hapag-Lloyd. We confirm your booking:

Booking Reference: HL20260510999
Vessel: HAMBURG EXPRESS
Voyage: 019W
Port of Loading: Tianjin Xingang
Port of Discharge: Hamburg
ETD: 2026-05-10
ETA: 2026-06-12
Carrier: Hapag-Lloyd

Equipment:
HLCU1122334 x 1 unit (40HC)
HLCU5566778 x 1 unit (40HC)

Commodity: General Cargo
Total Weight: 43,000 KGS

Best regards,
Hapag-Lloyd AG - Customer Service
```

**预期提取结果**:
```json
{
  "type": "booking_confirmation",
  "vessel": "HAMBURG EXPRESS",
  "voyage": "019W",
  "etd": "2026-05-10",
  "eta": "2026-06-12",
  "pol": "Tianjin Xingang",
  "pod": "Hamburg",
  "containers": ["HLCU1122334", "HLCU5566778"],
  "carrier": "Hapag-Lloyd",
  "booking_no": "HL20260510999"
}
```

---

## 示例 11: 订舱确认 (booking_confirmation) — 含缺失字段（船名待定）

```
发件人: booking@pil.com.sg
主题: Provisional Booking - PIL-BK-20260515-001

Dear Customer,

We have received your booking request and have provisionally allocated space:

Booking No: PIL-BK-20260515-001
Vessel: TBD (to be confirmed)
Voyage: TBD
Port of Loading: Guangzhou Nansha
Port of Discharge: Singapore
ETD: Approximately 2026-05-20
ETA: TBD
Carrier: Pacific International Lines (PIL)

Container: 1 x 20GP (number TBA)

Note: Vessel and voyage details will be confirmed 5 days prior to ETD.

PIL Customer Service
```

**预期提取结果** (部分字段为 null):
```json
{
  "type": "booking_confirmation",
  "vessel": "TBD",
  "voyage": "TBD",
  "etd": null,
  "eta": null,
  "pol": "Guangzhou Nansha",
  "pod": "Singapore",
  "containers": [],
  "carrier": "Pacific International Lines",
  "booking_no": "PIL-BK-20260515-001"
}
```

---

## 示例 12: 到港通知 (arrival_notice) — 大批量集装箱 CMA CGM

```
发件人: arrival.notice@cma-cgm.com
主题: 到港通知 / Arrival Notice - CMA CGM ANTOINE DE SAINT EXUPERY 0NW7MQ2MA

To: 进口部

船名 / Vessel: CMA CGM ANTOINE DE SAINT EXUPERY
航次 / Voyage: 0NW7MQ2MA
卸货港 / Port of Discharge: 上海洋山港 (Shanghai Yangshan)
预计到港 / ETA: 2026-06-03
船公司 / Carrier: CMA CGM

集装箱清单 / Container List:
1. CMAU1234560 (40HC)
2. CMAU1234561 (40HC)
3. CMAU1234562 (40HC)
4. CMAU1234563 (20GP)
5. CMAU1234564 (20GP)
6. CMAU1234565 (40HC)

请在到港后48小时内完成海关申报。
Please complete customs declaration within 48 hours of arrival.

CMA CGM China Operations
```

**预期提取结果**:
```json
{
  "type": "arrival_notice",
  "vessel": "CMA CGM ANTOINE DE SAINT EXUPERY",
  "voyage": "0NW7MQ2MA",
  "etd": null,
  "eta": "2026-06-03",
  "pol": null,
  "pod": "上海洋山港",
  "containers": ["CMAU1234560", "CMAU1234561", "CMAU1234562", "CMAU1234563", "CMAU1234564", "CMAU1234565"],
  "carrier": "CMA CGM",
  "booking_no": null
}
```
