from datarecon.i18n import DEFAULT_LANGUAGE, LANGUAGE_LABELS, LANGUAGE_OPTIONS, translate


def test_language_options_and_default():
    assert DEFAULT_LANGUAGE == "en"
    assert LANGUAGE_OPTIONS == ["en", "zh-Hans", "zh-Hant"]
    assert LANGUAGE_LABELS["zh-Hans"] == "简体中文"
    assert LANGUAGE_LABELS["zh-Hant"] == "繁體中文"


def test_simplified_chinese_translation():
    assert translate("Matched", "zh-Hans") == "匹配"
    assert translate("Reconciliation summary", "zh-Hans") == "对账汇总"
    assert translate("Duplicate keys", "zh-Hans") == "重复主键"
    assert translate("IDENTICAL", "zh-Hans") == "完全一致"
    assert translate("DISCREPANT", "zh-Hans") == "存在差异"
    assert translate("Changed fields", "zh-Hans") == "变化字段"
    assert translate("Difference values", "zh-Hans") == "差异数值"


def test_traditional_chinese_translation():
    assert translate("Matched", "zh-Hant") == "符合"
    assert translate("Reconciliation summary", "zh-Hant") == "對帳摘要"
    assert translate("Duplicate keys", "zh-Hant") == "重複主鍵"
    assert translate("IDENTICAL", "zh-Hant") == "完全相同"
    assert translate("DISCREPANT", "zh-Hant") == "有差異"
    assert translate("Changed fields", "zh-Hant") == "變更欄位"
    assert translate("Difference values", "zh-Hant") == "差異數值"


def test_english_and_unknown_language_fall_back_to_source_text():
    assert translate("Matched", "en") == "Matched"
    assert translate("Matched", "fr") == "Matched"
    assert translate("Unmapped text", "zh-Hans") == "Unmapped text"