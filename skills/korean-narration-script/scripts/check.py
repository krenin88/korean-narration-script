#!/usr/bin/env python3
# 한국어 TTS 낭독 문구에서 읽기 규칙 위반을 찾아 줄 번호와 함께 알리는 검사 스크립트
"""사용법: check.py [파일]  (파일이 없으면 표준 입력)

마크다운 표에 '낭독' 칸이 있으면 그 칸만 검사합니다. 고쳐 주지 않습니다.
오류가 있으면 종료 코드 1, 없으면(주의만 있어도) 0입니다.
"""
import re
import sys
import unicodedata

SINO = "[일이삼사오육칠팔구십백천만억]"
NATIVE = (
    "(?:(?:열|스무|스물|서른|마흔|쉰|예순|일흔|여든|아흔)(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉)?"
    "|두|세|석|네|넉|다섯|여섯|일곱|여덟|아홉)"
)
# 열, 여덟 뒤에서 첫소리가 ㄱ, ㄷ, ㅂ, ㅅ, ㅈ인 세는 말
COUNTER = "(?:개|번|장|병|잔|권|대|벌|살|가지|자루|그루|군데|송이|(?<![을를] 열 )(?<![을를] 열)(?:사람|시간|시|곳))"
# 세는 말 뒤에 올 수 있는 조사. 다른 글자가 이어지면 다른 낱말로 본다.
AFTER = "(?=(?:씩|째|쯤|은|는|이|가|을|를|에|에서|의|로|만|도|부터|까지|마다|요)?(?![가-힣]))"

# 숫자와 단위를 띄어 쓴 곳. 숫자는 음절 나열이 아니라 수의 짜임으로 읽어 '사이', '이사' 같은 낱말을 거른다.
DIGIT = "[일이삼사오육칠팔구]"
SECTION = f"(?=[일이삼사오육칠팔구십백천])(?:{DIGIT}?천)?(?:{DIGIT}?백)?(?:{DIGIT}?십)?{DIGIT}?"
NUMBER = (
    "(?:(?:열|스무|스물|서른|마흔|쉰|예순|일흔|여든|아흔)(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉)?"
    "|한두|두세|서너|네다섯|이삼|삼사|사오|오륙|육칠|칠팔|팔구|한|두|세|석|네|넉|다섯|여섯|일곱|여덟|아홉"
    f"|(?=[일이삼사오육칠팔구십백천만억영])(?:영|(?:(?:{SECTION})?억)?(?:(?:{SECTION})?만)?(?:{SECTION})?)"
    "(?:[쩜점][영일이삼사오육칠팔구]+)?)"
)
# 뒤에 다른 낱말이 올 일이 거의 없는 단위
CLEAR_UNIT = "퍼센트|밀리리터|리터|킬로미터|센티미터|밀리미터|미터|킬로그램|밀리그램|그램|기가바이트|개월|달러"
# 낱말의 첫 글자와 겹치기 쉬운 단위는 뒤에 조사 정도만 올 때 본다. 사람, 곳, 통, 부, 리는 오탐이 많아 뺐다.
UNIT = "시간|시|년도|년|월|일|분|초|원|층|세|살|개|명|번|대|장|권|도|달|마리|자루|송이|그루|가지|량"
SUFFIX = (
    "(?:씩|째|쯤|은|는|이|가|을|를|에게|에서|에|의|으로|로|만|도|부터|까지|마다|요|간|짜리|동안|정도"
    "|이나|이면|이라|인|입니다|이에요|과|와)*(?![가-힣])"
)
SPACED = rf"(?<![가-힣])(?P<number>{NUMBER}) (?:(?:{CLEAR_UNIT})|(?P<unit>{UNIT})(?={SUFFIX}))"

ERRORS = [
    (r"(?<![가-힣])(?:육|십) ?월(?![급세간])", "유월, 시월로 씁니다"),
]

WARNINGS = [
    (rf"(?<![가-힣]){NATIVE} ?(?:퍼센트|밀리리터|리터(?!러)|킬로미터|센티미터|밀리미터|미터(?!기)|킬로그램|밀리그램|그램)",
     "외래어 단위 앞은 한자어 수로 읽습니다"),
    # 년/연
    (r"(?<![가-힣])(?:생산|제작|설립|발행|출생|회계|기준|해당|당해|사업|졸업|입학|출시) ?년도", "'연도'로 씁니다"),
    (rf"(?<![가-힣]){SINO}*[십백천]{SINO}* ?연도", "숫자 뒤에서는 '년도'입니다"),
    (rf"(?<![가-힣]){SINO}+ 연(?= ?(?:동안|만에)| (?:전|후|뒤)(?![가-힣])|째|[.,?!]|$)", "숫자 뒤에서는 '년'입니다"),
    # 붙여 쓴 꼴. '사연', '만연'은 낱말이라 뺀다.
    (rf"(?<![가-힣])(?![사만]연){SINO}+연(?= ?(?:동안|만에)|째)", "숫자 뒤에서는 '년'입니다"),
    (rf"(?<![가-힣])(?<![가-힣] )년 {SINO}+(?:쩜[영일이삼사오육칠팔구]+)? ?퍼센트", "낱말 첫머리에서는 '연'입니다"),
    (rf"(?<![가-힣]){SINO}+ ?점 ?[영일이삼사오육칠팔구]+ ?(?:퍼센트|킬로|미터|리터|그램|밀리|센티)"
     rf"|(?<![가-힣]){SINO}+점[영일이삼사오육칠팔구]{{2,}}(?![가-힣])",
     "소수점은 '쩜'으로 적습니다"),
    (rf"(?:여덟 ?|(?<![가-힣])열(?: |(?=번|개|살|시|잔|권|장|벌|가지|자루|그루|군데|송이|사람|곳))){COUNTER}{AFTER}", "된소리: 뒤의 세는 말을 소리 나는 대로 적습니다"),
    (r"발바닥|술잔|눈동자|갈등|(?<![가-힣])(?:길가(?!메)|일시|발전|열둘|열셋|스물다섯)"
     r"|여덟(?:에|이|은|을|의)|할 것을|할 수는|구독 눌러",
     "된소리·연음: 규칙 문서 4절의 낱말입니다"),
]


def batchim_warnings(line):
    # '열'이 틀리고 '렬'이 맞는 경우(행열)는 오탐이 많아(과열, 발열) 보지 않는다.
    for m in re.finditer(r"(?<=[가-힣])[률렬율]", line):
        jong = (ord(line[m.start() - 1]) - 0xAC00) % 28
        open_or_n = jong in (0, 4)  # 받침 없음 또는 ㄴ
        ch = m.group()
        if ch in "률렬" and open_or_n:
            yield line[m.start() - 1 : m.end()], f"모음·ㄴ 받침 뒤에서는 '{'율' if ch == '률' else '열'}'입니다"
        elif ch == "율" and not open_or_n and line[m.end() : m.end() + 1] not in ("곡", "법", "동", "무"):
            yield line[m.start() - 1 : m.end()], "이 받침 뒤에서는 '률'입니다"


def spacing_warnings(line):
    for m in re.finditer(SPACED, line):
        number, unit, after = m["number"], m["unit"], line[m.end() :]
        # '한 번'과 '한번'은 뜻이 다르다.
        if number == "한" and (unit or "") == "번":
            continue
        # '문을 열 시간'의 '열'은 수가 아니다.
        if number == "열" and unit in ("시간", "시") and re.search("[을를] $", line[: m.start()]):
            continue
        if unit:
            # '이 분', '이 사람', '만 원', '사 주다'처럼 수가 아닐 수 있는 한 글자
            allowed = {"월": "이일사구", "년": "일사구", "분": "일사구", "초": "일사구"}.get(unit, "")
            if number in ("한", "이", "일", "사", "구", "만", "억", "영") and number not in allowed:
                continue
            # '세 대'(세대), '삼 대 일'(점수)
            if unit == "대" and (len(number) == 1 or re.match(f" ?{SINO}", after)):
                continue
        yield m.group(), "숫자와 단위는 붙여 씁니다"


def leftovers(line):
    """낭독 칸에 남으면 안 되는 숫자, 영문, 기호."""
    kinds = []
    for ch in line:
        cat = unicodedata.category(ch)
        if cat[0] == "N":
            kinds.append("숫자")
        elif re.match("[A-Za-zＡ-Ｚａ-ｚ]", ch):
            kinds.append("영문")
        elif cat[0] == "S" or ch in "~～%％‰&＆@#*/":
            kinds.append("기호")
        else:
            kinds.append(None)
    start = 0
    for i in range(1, len(line) + 1):
        if i == len(line) or kinds[i] != kinds[start]:
            if kinds[start]:
                yield line[start:i], f"남은 {kinds[start]}"
            start = i


def targets(lines):
    """(줄 번호, 검사할 글). '낭독' 표가 있으면 그 칸만, 없으면 모든 줄."""
    cells, column, found = [], None, False
    for number, line in enumerate(lines, 1):
        if not line.lstrip().startswith("|"):
            column = None
            continue
        row = [c.strip() for c in line.strip().strip("|").split("|")]
        if column is None:
            names = [c.strip("*` ") for c in row]
            column = names.index("낭독") if "낭독" in names else -1
            found = found or column >= 0
        elif column >= 0 and column < len(row) and not re.fullmatch(r":?-+:?", row[column]):
            cells.append((number, row[column]))
    return cells if found else list(enumerate(lines, 1))


def check(text):
    """(줄 번호, '오류' 또는 '주의', 걸린 글, 이유) 목록."""
    results = []
    for number, line in targets(unicodedata.normalize("NFC", text).splitlines()):
        results += [(number, "오류", found, why) for found, why in leftovers(line)]
        for level, rules in (("오류", ERRORS), ("주의", WARNINGS)):
            for pattern, why in rules:
                results += [(number, level, m.group(), why) for m in re.finditer(pattern, line)]
        for warn in (batchim_warnings, spacing_warnings):
            results += [(number, "주의", found, why) for found, why in warn(line)]
    return results


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            text = f.read()
    else:
        text = sys.stdin.buffer.read().decode("utf-8-sig")
    results = check(text)
    for number, level, found, why in results:
        print(f"{number}: {level} '{found}' - {why}")
    errors = sum(level == "오류" for _, level, _, _ in results)
    print(f"오류 {errors}건, 주의 {len(results) - errors}건")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
