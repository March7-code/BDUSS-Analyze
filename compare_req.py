import urllib.parse

# save6 成功的���求 URL 参数
save6_url = 'devuid=1423246409268&clienttype=1&channel=android_12_22041216C_bd-netdisk_1001190i&version=9.6.8&logid=MTc2NzI5MDMxMDkyMixmZTgwOjpmMzk0OjE2YzE6NjEzMjpiNTk2JXdsYW4wLDU1ODc2Ng&vip=0&firstlaunchtime=1767272947&time=1767290311873&cuid=17CB340104311C60F719A54D89031770%7CCB7NCDHSV&network_type=wifi&apn_id=1_-1&freeisp=0&queryfree=1&rand=68fb608052e0cdfa86efd01cfecec5a9a3358146'

# 当前请求 URL 参数
current_url = 'clienttype=1&channel=android_12_22041216C_bd-netdisk_1001190i&version=9.6.8&vip=0&network_type=wifi&time=1767290418186&logid=MTc2NzI5MDQxODE4NiwxOTIuMTY4LjAuMTA2LDU1OTMwNg%3D%3D&apn_id=1_-1&freeisp=0&queryfree=1&devuid=142324640926468&cuid=17CB340104311C60F719A54D89031770%7CCB7NCDHSV&firstlaunchtime=1767272947&rand=8f60bcb03be0b7877d185f0cd95f1fdd9a59c6ee'

# 解析参数
save6_params = dict(urllib.parse.parse_qsl(save6_url))
current_params = dict(urllib.parse.parse_qsl(current_url))

print('=== URL Param Differences ===')
all_keys = sorted(set(save6_params.keys()) | set(current_params.keys()))
for key in all_keys:
    s_val = save6_params.get(key, 'MISSING')
    c_val = current_params.get(key, 'MISSING')
    if s_val != c_val:
        print(f'{key}:')
        print(f'  save6:   {s_val}')
        print(f'  current: {c_val}')
        print()

# 比较 Cookie 顺序
print('=== Cookie Order Comparison ===')
save6_cookie = "BDUSS=jg5elZGMnFwczd4ek42ZmI2Qnp4Z1dJZnBBamVnb1RMcGFIcUpDbFNLZzE0bmRwSVFBQUFBJCQAAAAAAQAAAAEAAABBfsugZ2VqdmZjNDczOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADVVUGk1VVBpR; PANPSC=7271603197990456843%3Au9Rut0jYI4pTRtqa4gEXSlcS2d9ns3O5C61tf8CKQkjNMhmoVFp8QnAy8T66GFwAz81ttRoL0tCck0T9AttkQeJEKVZg82vZY7wZxXKUp8%2FkKJ8LJAstB9nzWX47O8AW9o%2BE1b88CJDsGg%2BXSX44rYYRrNcBPdtN%2BwocAWIasjKA0qQuzvduobtbT0VT6%2BsulR186M70GuEb3j0%2F2OjBKzjKEsBMO3vtp4vHGvkZXLSFiwf2XC%2BsCQrEw5OHSdQkmLa480pTaf5AaYqkWTuhbsycMld%2FuBJvWVslVgzfWbNOcnfmvgj2t5KxVlqrIDxM; STOKEN=100e6b080f276d9e18c0e73ac3adf3cd27c84fee876873e00917391f8db24635; BDPP_NDID=fbAHR_xW8FLZp5J93CIAsC_WNF6WeT5CWbDysWBVu3EQYRi9BfBzMJ9Ei; BDPP_GID="

current_cookie = "BDUSS=jg5elZGMnFwczd4ek42ZmI2Qnp4Z1dJZnBBamVnb1RMcGFIcUpDbFNLZzE0bmRwSVFBQUFBJCQAAAAAAQAAAAEAAABBfsugZ2VqdmZjNDczOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADVVUGk1VVBpR; STOKEN=100e6b080f276d9e18c0e73ac3adf3cd27c84fee876873e00917391f8db24635; PANPSC=7271603197990456843%3Au9Rut0jYI4pTRtqa4gEXSlcS2d9ns3O5C61tf8CKQkjNMhmoVFp8QnAy8T66GFwAz81ttRoL0tCck0T9AttkQeJEKVZg82vZY7wZxXKUp8%2FkKJ8LJAstB9nzWX47O8AW9o%2BE1b88CJDsGg%2BXSX44rYYRrNcBPdtN%2BwocAWIasjKA0qQuzvduobtbT0VT6%2BsulR186M70GuEb3j0%2F2OjBKzjKEsBMO3vtp4vHGvkZXLSFiwf2XC%2BsCQrEw5OHSdQkmLa480pTaf5AaYqkWTuhbsycMld%2FuBJvWVslVgzfWbNOcnfmvgj2t5KxVlqrIDxM; BDPP_NDID=fbAHR_xW8FLZp5J93CIAsC_WNF6WeT5CWbDysWBVu3EQYRi9BfBzMJ9Ei"

def parse_cookie(cookie_str):
    parts = cookie_str.split('; ')
    return [p.split('=')[0] for p in parts if p]

print(f'save6 Cookie 顺序: {parse_cookie(save6_cookie)}')
print(f'current Cookie 顺序: {parse_cookie(current_cookie)}')

# 比较 devuid 值
print()
print('=== devuid Value ===')
print(f'save6:   1423246409268')
print(f'current: 142324640926468')
