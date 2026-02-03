# -*- coding: utf-8 -*-
"""
RC4 加密模块
"""

# RC4 密钥（固定）
RC4_KEY = "7FED2719FC7E4D5602FB1D9D11AFA01B"


class BaiduRC4:
    """百度 RC4 加密/解密"""

    def __init__(self, key: str = RC4_KEY):
        self.key = key

    def crypt(self, data: bytes) -> bytes:
        """RC4 加密/解密"""
        S = list(range(256))
        key_bytes = [ord(self.key[i % len(self.key)]) for i in range(256)]

        j = 0
        for i in range(256):
            j = ((j + S[i]) + key_bytes[i]) % 256
            S[i], S[j] = S[j], S[i]

        result = bytearray()
        i = j = 0
        for byte in data:
            i = (i + 1) % 256
            j = (S[i] + j) % 256
            S[i], S[j] = S[j], S[i]
            val = S[(S[i] + (S[j] % 256)) % 256]
            result.append(byte ^ val)

        return bytes(result)

    def encrypt(self, data: str) -> bytes:
        return self.crypt(data.encode('utf-8'))

    def decrypt(self, data: bytes) -> str:
        return self.crypt(data).decode('utf-8')
