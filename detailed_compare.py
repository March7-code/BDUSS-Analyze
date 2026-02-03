#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import urllib.parse
import base64
import json

# save6 成功的请求
save6_request = {
    "url": "https://pan.baidu.com/mbox/relation/query?devuid=1423246409268&clienttype=1&channel=android_12_22041216C_bd-netdisk_1001190i&version=9.6.8&logid=MTc2NzI5MDMxMDkyMixmZTgwOjpmMzk0OjE2YzE6NjEzMjpiNTk2JXdsYW4wLDU1ODc2Ng&vip=0&firstlaunchtime=1767272947&time=1767290311873&cuid=17CB340104311C60F719A54D89031770%7CCB7NCDHSV&network_type=wifi&apn_id=1_-1&freeisp=0&queryfree=1&rand=68fb608052e0cdfa86efd01cfecec5a9a3358146",
    "cookie": "BDUSS=jg5elZGMnFwczd4ek42ZmI2Qnp4Z1dJZnBBamVnb1RMcGFIcUpDbFNLZzE0bmRwSVFBQUFBJCQAAAAAAQAAAAEAAABBfsugZ2VqdmZjNDczOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADVVUGk1VVBpR; PANPSC=7271603197990456843%3Au9Rut0jYI4pTRtqa4gEXSlcS2d9ns3O5C61tf8CKQkjNMhmoVFp8QnAy8T66GFwAz81ttRoL0tCck0T9AttkQeJEKVZg82vZY7wZxXKUp8%2FkKJ8LJAstB9nzWX47O8AW9o%2BE1b88CJDsGg%2BXSX44rYYRrNcBPdtN%2BwocAWIasjKA0qQuzvduobtbT0VT6%2BsulR186M70GuEb3j0%2F2OjBKzjKEsBMO3vtp4vHGvkZXLSFiwf2XC%2BsCQrEw5OHSdQkmLa480pTaf5AaYqkWTuhbsycMld%2FuBJvWVslVgzfWbNOcnfmvgj2t5KxVlqrIDxM; STOKEN=100e6b080f276d9e18c0e73ac3adf3cd27c84fee876873e00917391f8db24635; BDPP_NDID=fbAHR_xW8FLZp5J93CIAsC_WNF6WeT5CWbDysWBVu3EQYRi9BfBzMJ9Ei; BDPP_GID=",
    "post_body": "appid=250528&user_list=QD03%2FrSbJZoGgckZuiRAnyrHFcxSZeuI1SbDbTa%2FHA5iVcX8KH3Ni0FjMdasjtsWQEOt6pHv8HnqL%2Bjmhz5gMHaoe78LXrSYybA3vL92QHInwwxpjw&encrypt=1&need_relation=1&bdstoken=97d2d8fae693c54737124e26345c7a9a",
}

# 当前请求
current_request = {
    "url": "https://pan.baidu.com/mbox/relation/query?clienttype=1&channel=android_12_22041216C_bd-netdisk_1001190i&version=9.6.8&vip=0&network_type=wifi&time=1767290821670&logid=MTc2NzI5MDgyMTY3MCwxOTIuMTY4LjAuMTA2LDY4MDg1OQ%3D%3D&apn_id=1_-1&freeisp=0&queryfree=1&devuid=1423246409268&cuid=17CB340104311C60F719A54D89031770%7CCB7NCDHSV&firstlaunchtime=1767272947&rand=2b1d9184cc0b23c1dd1bcf8a45f0a003b70d1ffa",
    "cookie": "BDUSS=jg5elZGMnFwczd4ek42ZmI2Qnp4Z1dJZnBBamVnb1RMcGFIcUpDbFNLZzE0bmRwSVFBQUFBJCQAAAAAAQAAAAEAAABBfsugZ2VqdmZjNDczOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADVVUGk1VVBpR; PANPSC=7271603197990456843%3Au9Rut0jYI4pTRtqa4gEXSlcS2d9ns3O5C61tf8CKQkjNMhmoVFp8QnAy8T66GFwAz81ttRoL0tCck0T9AttkQeJEKVZg82vZY7wZxXKUp8%2FkKJ8LJAstB9nzWX47O8AW9o%2BE1b88CJDsGg%2BXSX44rYYRrNcBPdtN%2BwocAWIasjKA0qQuzvduobtbT0VT6%2BsulR186M70GuEb3j0%2F2OjBKzjKEsBMO3vtp4vHGvkZXLSFiwf2XC%2BsCQrEw5OHSdQkmLa480pTaf5AaYqkWTuhbsycMld%2FuBJvWVslVgzfWbNOcnfmvgj2t5KxVlqrIDxM; STOKEN=100e6b080f276d9e18c0e73ac3adf3cd27c84fee876873e00917391f8db24635; BDPP_NDID=fbAHR_xW8FLZp5J93CIAsC_WNF6WeT5CWbDysWBVu3EQYRi9BfBzMJ9Ei; BDPP_GID=",
}

# 解析 URL 参数
def parse_url(url):
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    # 保持顺序
    return dict(urllib.parse.parse_qsl(parsed.query))

save6_params = parse_url(save6_request["url"])
current_params = parse_url(current_request["url"])

print("=" * 80)
print("URL 参数对比 (按顺序)")
print("=" * 80)

save6_pairs = list(urllib.parse.parse_qsl(urllib.parse.urlparse(save6_request["url"]).query))
current_pairs = list(urllib.parse.parse_qsl(urllib.parse.urlparse(current_request["url"]).query))

print(f"\nsave6 参数顺序 ({len(save6_pairs)} 个):")
for i, (k, v) in enumerate(save6_pairs, 1):
    print(f"  {i}. {k}={v[:50]}..." if len(v) > 50 else f"  {i}. {k}={v}")

print(f"\ncurrent 参数顺序 ({len(current_pairs)} 个):")
for i, (k, v) in enumerate(current_pairs, 1):
    print(f"  {i}. {k}={v[:50]}..." if len(v) > 50 else f"  {i}. {k}={v}")

print("\n" + "=" * 80)
print("POST Body 对比")
print("=" * 80)

save6_post = dict(urllib.parse.parse_qsl(save6_request["post_body"]))
print(f"\nsave6 POST Body:")
for k, v in save6_post.items():
    print(f"  {k}: {v[:100]}..." if len(v) > 100 else f"  {k}: {v}")

print("\n" + "=" * 80)
print("Cookie 对比")
print("=" * 80)

def parse_cookie(cookie_str):
    parts = cookie_str.split("; ")
    result = {}
    for part in parts:
        if "=" in part:
            k, v = part.split("=", 1)
            result[k] = v
    return result

save6_cookie_dict = parse_cookie(save6_request["cookie"])
current_cookie_dict = parse_cookie(current_request["cookie"])

print(f"\nsave6 Cookie 顺序:")
parts = save6_request["cookie"].split("; ")
for i, part in enumerate(parts, 1):
    if "=" in part:
        k, v = part.split("=", 1)
        print(f"  {i}. {k}={v[:50]}..." if len(v) > 50 else f"  {i}. {k}={v}")

print(f"\ncurrent Cookie 顺序:")
parts = current_request["cookie"].split("; ")
for i, part in enumerate(parts, 1):
    if "=" in part:
        k, v = part.split("=", 1)
        print(f"  {i}. {k}={v[:50]}..." if len(v) > 50 else f"  {i}. {k}={v}")

print("\n" + "=" * 80)
print("关键差异")
print("=" * 80)

# URL 参数顺序差异
save6_keys = [k for k, v in save6_pairs]
current_keys = [k for k, v in current_pairs]

if save6_keys != current_keys:
    print("\n[!] URL 参数顺序不同:")
    print(f"  save6:   {save6_keys}")
    print(f"  current: {current_keys}")

# rand 值
print(f"\n[*] rand 值:")
print(f"  save6:   {save6_params.get('rand')}")
print(f"  current: {current_params.get('rand')}")

# time 值
print(f"\n[*] time 值:")
print(f"  save6:   {save6_params.get('time')}")
print(f"  current: {current_params.get('time')}")

# logid 值
print(f"\n[*] logid 值:")
print(f"  save6:   {save6_params.get('logid')}")
print(f"  current: {current_params.get('logid')}")
