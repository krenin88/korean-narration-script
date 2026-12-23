# 규칙 문서의 맞음/틀림 예로 check.py를 확인하는 테스트
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = next(Path(__file__).resolve().parent.parent.glob("skills/*/SKILL.md")).parent
SCRIPT = SKILL / "scripts" / "check.py"
sys.path.insert(0, str(SCRIPT.parent))
from check import check  # noqa: E402


def levels(text):
    return {level for _, level, _, _ in check(text)}


class CheckTest(unittest.TestCase):
    def assert_level(self, level, *samples):
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(levels(sample), {level} if level else set())

    def test_leftovers_are_errors(self):
        for sample in (
            "8~12회씩", "2.75% → 3.00%", "TV 보실 때", "영하 오 ℃", "연구 & 개발",
            "삼~오", "삼 %", "에서 → 로", "①번", "육월", "십월 이십이일", "육 월",
        ):
            with self.subTest(sample=sample):
                self.assertIn("오류", levels(sample))

    def test_doc_correct_examples_are_clean(self):
        self.assert_level(
            None,
            "여덜뻔에서 열두번씩, 일주일에 두번 이상요",
            "발빠닥으로 바닥을 밀며 일어나요",
            "기준금리 이쩜칠오퍼센트에서 삼퍼센트로",
            "다음 결정은 시월 이십이일입니다",
            "티비 보실 때", "유월", "오월에서 유월", "다섯살", "세달", "일리터", "두명", "여덟명",
            "영쩜이오퍼센트포인트", "삼에서 오퍼센트", "두세명", "서너초에", "영하 오도",
            "두시 삼십분에", "이천이십육년 유월", "오십일명에게", "삼개월", "십이퍼센트", "일쩜오리터",
            "칠만 오천원", "천이백억원", "이십사시간",
            "십이억 삼천사백오십육만 칠천팔백구십팔",
            "일년, 연 삼퍼센트", "이천이십육년도, 생산 연도",
            "비율, 환율, 할인율, 합격률", "나열, 분열", "운량, 구름양, 에너지양",
            "오십량", "십리, 그럴 리가", "십육, 육십육, 육천육백", "오륙도, 사륙판",
            "신여성, 해외여행, 연이율, 중노동", "신년도",
            "열깨, 여덜짱, 여덜뻔, 열뚤, 열쎗, 스물따섯",
            "갈뜽, 일씨, 발쩐, 할꺼슬, 할쑤는, 여덜베서, 구동눌러",
            "콩밥, 불고기, 물장난, 손발",
        )

    def test_spaced_number_and_unit_warn(self):
        for sample in (
            "두 시", "삼십 분에", "이십이 일입니다", "시월 이 일간 아니라 삼 일", "이천이십육 년", "팔 월", "이 월",
            "오십일 명에게", "삼 개월", "십이 퍼센트", "이 퍼센트", "이쩜칠오 퍼센트", "일쩜오 리터",
            "칠만 오천 원", "천이백억 원", "서너 초에", "열두 번씩", "두 번", "이삼 일이면", "삼십 대 직장인", "영하 오 도",
        ):
            with self.subTest(sample=sample):
                self.assertIn("숫자와 단위는 붙여 씁니다", [why for *_, why in check(sample)])

    def test_words_that_stay_apart(self):
        self.assert_level(
            None,
            "이 번 출구", "이 분", "이 사람", "만 나이", "만 원", "한 번", "세 대", "삼 대 일로",
            "이 일", "이 시간", "이 개는", "이 장에서", "사 주세요", "구 시가지", "사이 시간에",
            "이사 일정", "오이 개수", "두 부", "두 통", "세 도시", "두 분야", "회사 명의",
        )

    def test_joined_forms_still_warn(self):
        self.assert_level(
            "주의",
            "두퍼센트", "이천이십육연도", "십연 동안", "일연 동안", "년 삼퍼센트", "여덟번", "열개",
            "열시 삼십분", "열시간", "이점칠오퍼센트",
        )
        self.assert_level(None, "연 삼퍼센트", "사연 동안", "만연째")

    def test_known_false_positive_traps(self):
        self.assert_level(
            None,
            "여덟도, 여덟과", "열두번", "비율", "합격률", "지점", "장점", "만점", "큰 이점이 있습니다",
            "삼점 슛", "중요한 퍼센트", "교육 월간지", "이 연도", "사연.", "삼 연속", "삼 연패",
            "열대야", "열병", "문을 열 시간", "문을 열 곳", "마음을 열 사람", "법률, 선율, 율곡",
        )

    def test_doc_wrong_examples_warn(self):
        self.assert_level(
            "주의",
            "두 퍼센트", "스물한 리터",
            "일 연 동안", "일 연.", "년 삼 퍼센트", "이천이십육 연도", "생산 년도",
            "비률", "합격율", "나렬", "분렬",
            "이점칠오", "이점오 퍼센트",
            "여덟 번", "여덟 장", "열 개", "열 사람", "열 시간", "여덟번",
            "발바닥", "길가", "술잔", "눈동자", "갈등", "일시", "발전",
            "열둘", "열셋", "스물다섯", "여덟에서", "할 것을", "할 수는", "구독 눌러",
        )

    def test_only_reading_column_of_table(self):
        table = (
            "| 자막 | 낭독 |\n|---|---|\n| TV 3대 | 티비 세 대 |\n| 10월 | 십월 |\n\n"
            "확인 필요: AI 3\n"
        )
        self.assertEqual([(n, found) for n, _, found, _ in check(table)], [(4, "십월")])

    def test_rules_doc_first_table_is_clean(self):
        doc = (SKILL / "references" / "reading-rules.md").read_text(encoding="utf-8")
        section = doc.split("## 1.")[1].split("## 2.")[0]
        self.assertEqual(check(section), [])

    def test_rules_doc_homonym_table_is_clean(self):
        doc = (SKILL / "references" / "reading-rules.md").read_text(encoding="utf-8")
        section = doc.split("### 2-2.")[1].split("### 2-3.")[0]
        self.assertEqual(check(section), [])

    def test_exit_code_and_line_number(self):
        def run(text):
            return subprocess.run([sys.executable, str(SCRIPT)], input=text.encode(), capture_output=True)

        bad = run("좋아요\n3개\n")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("2: 오류 '3'", bad.stdout.decode())
        self.assertEqual(run("발바닥").returncode, 0)
        self.assertEqual(run("좋아요").returncode, 0)


if __name__ == "__main__":
    unittest.main()
