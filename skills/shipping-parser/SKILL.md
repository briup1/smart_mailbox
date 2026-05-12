---
name: shipping-parser
description: 解析海运相关邮件，提取船名、航次、ETD/ETA、装卸港、箱号等结构化信息。当邮件内容涉及海运、航运、订舱、提单、集装箱、港口时触发。
---

# shipping-parser

## Overview

解析海运相关邮件，根据邮件子类型提取结构化信息。

## Instructions

当邮件被分类为 shipping 时，按以下步骤处理：

### Step 1: 识别邮件子类型

判断邮件属于以下哪种子类型：

- `booking_confirmation` - 订舱确认：包含订舱号、船名航次、箱量等信息
- `arrival_notice` - 到货通知：包含预计到港时间、卸货港、箱号等信息
- `bill_of_lading` - 提单：包含提单号、船名航次、装卸港、箱号等信息
- `rate_quote` - 运价报价：包含起运港、目的港、运价、有效期等信息

### Step 2: 提取结构化字段

从邮件内容中提取以下字段（无法识别的字段设为 null）：

| 字段 | 说明 | 格式 |
|------|------|------|
| type | 邮件子类型 | booking_confirmation / arrival_notice / bill_of_lading / rate_quote |
| vessel | 船名 | 自由文本，如 "COSCO SHIPPING STAR" |
| voyage | 航次 | 自由文本，如 "023E" |
| etd | 预计开航日 | YYYY-MM-DD |
| eta | 预计到港日 | YYYY-MM-DD |
| pol | 装货港 (Port of Loading) | 自由文本，如 "Shanghai" |
| pod | 卸货港 (Port of Discharge) | 自由文本，如 "Rotterdam" |
| containers | 箱号列表 | 格式为4字母+7数字的数组，如 ["CSLU1234567", "CSLU7654321"] |
| carrier | 船公司 | 自由文本，如 "COSCO", "Maersk", "MSC" |
| booking_no | 订舱号 | 自由文本 |

### Step 3: 验证提取结果

对提取的字段进行基本验证：

- 箱号格式：4个字母 + 7个数字（如 CSLU1234567）
- 日期格式：YYYY-MM-DD
- 如果发现格式不一致，保留原始值但标注可能的错误

### Step 4: 返回结构化 JSON

将提取结果放入 skill_data 字段中返回。如果需要参考更多示例，可以使用 read_file 工具查看 examples.md 文件获取更多海运邮件样本。

## 输出示例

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
