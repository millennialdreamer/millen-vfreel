"""付费配音接口被拒时，按 HTTP 状态码补一句人话：是钥匙不对、音色没开通，还是额度用完。各家通用。"""
from ..ui import t

HINTS = {
    400: ("请求本身不对：多半是音色编号写错，或这句文字里有接口不认的字符",
          "the request itself is wrong: the voice id is probably mistyped, or the line has characters the service does not accept"),
    401: ("钥匙不对或过期：从控制台重新复制一遍，注意别带空格和换行",
          "the key is wrong or expired: copy it again from the console, without spaces or line breaks"),
    403: ("钥匙对，但这个音色没开通、没下单，或钥匙没有这项权限：去控制台给这个音色开通",
          "the key works, but this voice is not enabled or purchased, or the key lacks this permission: enable the voice in the console"),
    429: ("额度、并发或余额用完了：看控制台的用量和余额，过一会儿再试",
          "quota, concurrency or balance ran out: check usage and balance in the console, then try again later"),
}   # (中文, English)：用到时才按界面语言挑


def hint(code: int) -> str:
    pair = HINTS.get(int(code)) or (("对方服务器出错，过一会儿再试", "the service had a server error: try again later") if int(code) >= 500 else None)
    if not pair:
        return ""
    h = t(*pair)
    return t(f"。多半是：{h}", f". Likely cause: {h}")
