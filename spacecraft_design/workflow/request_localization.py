import re


UNIT_SIZE_PATTERN = r"(\d+(?:\.\d+)?)\s*[uU](?:立方星)?"
RESOLUTION_PATTERN = (
    r"(?:(?:分辨率|resolution)(?:不低于|优于|达到|为|[:：])?\s*"
    r"(\d+(?:\.\d+)?)\s*(?:m|米)|(\d+(?:\.\d+)?)\s*(?:m|米)\s*"
    r"(?:分辨率|resolution))"
)
REVISIT_PATTERN = (
    r"(?:(?:重访|revisit)(?:周期|time)?(?:不超过|优于|为|[:：])?\s*"
    r"(\d+(?:\.\d+)?)\s*(?:天|day)|(\d+(?:\.\d+)?)\s*(?:天|day)\s*"
    r"(?:重访|revisit))"
)
MASS_LIMIT_PATTERN = (
    r"(?:质量|mass)(?:不超过|小于|limit|[:：])?\s*"
    r"(\d+(?:\.\d+)?)\s*kg"
)


def detect_mission_family(text: str) -> str:
    lunar = re.search(r"月球|绕月|月表|lunar|moon", text, re.I)
    earth = re.search(
        r"地球观测|遥感|灾害监测|Earth observation|remote sensing",
        text,
        re.I,
    )
    communications = re.search(
        r"星链|宽带通信|通信卫星|通信星座|broadband communications?|"
        r"communications? satellite|Starlink|telemetry relay",
        text,
        re.I,
    )
    if lunar and earth:
        raise ValueError(
            "Mission text contains conflicting Earth and lunar mission families"
        )
    if lunar:
        return "lunar_observation"
    if earth:
        return "earth_observation"
    if communications:
        return "leo_communications"
    return "earth_observation"


def detect_requested_capabilities(text: str, family: str) -> list[str]:
    requested = []
    if re.search(
        r"communications? relay|telemetry relay|relay service|"
        r"通信中继|遥测中继|数据中继",
        text,
        re.I,
    ):
        requested.append("communications_relay")
    if family == "earth_observation" and re.search(
        r"broadband communications?|multibeam communications?|"
        r"宽带通信|多波束通信",
        text,
        re.I,
    ):
        requested.append("multibeam_communications")
    return requested


def duration_days(text: str) -> int | None:
    match = re.search(
        r"(?:任务寿命|设计寿命|寿命|mission\s+lifetime|lifetime)"
        r"\s*(?:(?:不少于|不低于|为|of|[:：])\s*)?"
        r"(\d+(?:\.\d+)?)\s*(天|日|days?|years?|年)",
        text,
        re.I,
    )
    if match:
        value = float(match.group(1))
        unit = match.group(2).lower()
    else:
        word_match = re.search(
            r"\b(one|two|three|four|five|six|seven|eight|nine|ten)"
            r"[- ]years?\s+(?:mission\s+)?lifetime\b",
            text,
            re.I,
        )
        if not word_match:
            return None
        value = float(
            {
                "one": 1,
                "two": 2,
                "three": 3,
                "four": 4,
                "five": 5,
                "six": 6,
                "seven": 7,
                "eight": 8,
                "nine": 9,
                "ten": 10,
            }[word_match.group(1).lower()]
        )
        unit = "years"
    return int(
        round(
            value * 365
            if unit in {"年", "year", "years"}
            else value
        )
    )


def payload_name(text: str) -> str:
    if re.search(
        r"星链|宽带通信|通信卫星|broadband communications?|"
        r"communications? satellite|Starlink",
        text,
        re.I,
    ):
        return "多波束宽带通信与遥测中继载荷"
    if re.search(r"高光谱|hyperspectral", text, re.I):
        return "小型高光谱成像载荷"
    if re.search(r"红外|infrared", text, re.I):
        return "小型红外成像载荷"
    if re.search(r"多光谱|multispectral", text, re.I):
        return "小型多光谱成像载荷"
    if re.search(r"雷达|SAR|synthetic aperture", text, re.I):
        return "合成孔径雷达载荷（当前详细模型缺失）"
    return "任务载荷类型待进一步确认"


def mission_name(family: str) -> str:
    prefix = {
        "lunar_observation": "月球观测",
        "earth_observation": "地球观测",
        "leo_communications": "近地轨道宽带通信",
    }[family]
    return f"用户需求驱动的{prefix}卫星"


def is_sun_synchronous(text: str) -> bool:
    return bool(re.search(r"太阳同步|sun[- ]?synchronous|\bSSO\b", text, re.I))


def central_body_label(family: str) -> str:
    return "月球" if family == "lunar_observation" else "地球"
