---
name: ip-location
description: >
  Use this skill when the user asks to inspect an IP address, infer approximate
  current location from public IP, identify city/timezone/ISP, or reason about
  proxy, mobile, hosting, or network metadata.
version: 1.0.0
priority: 20
allowed_tools:
  - get_ip_info
triggers:
  - ip
  - ip地址
  - ip 地址
  - 公网ip
  - 当前ip
  - 当前位置
  - 当前城市
  - 我在哪
  - 定位
  - 时区
  - 运营商
  - isp
  - proxy
  - vpn
---

# IP Location

Use this skill only for IP lookup and approximate location/network metadata.

## Workflow

1. Identify whether the user supplied an IP address.
   - If yes, call `get_ip_info({"ip": "<ip>"})`.
   - If no and the user asks about current public IP or approximate current location, call `get_ip_info({})`.

2. Explain results in Chinese:
   - IP
   - Approximate country, region, city
   - Timezone
   - ISP or organization
   - Proxy, mobile, or hosting flags when present

## Rules

- IP location is approximate. Always state that limitation.
- Do not call weather or web search tools from this skill.

