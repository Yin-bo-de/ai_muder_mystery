from backend.schemas.game import CaseInfo, Suspect, Clue, CaseData

def test_case_info():
    case_info = CaseInfo(
        死者信息="张三，男，45岁，公司老板",
        死因="锐器刺中心脏死亡",
        死亡时间="昨晚10点左右",
        案发地点="张三家中书房"
    )
    assert case_info.死者信息 == "张三，男，45岁，公司老板"
    assert case_info.死因 == "锐器刺中心脏死亡"

def test_suspect():
    suspect = Suspect(
        id="1",
        姓名="李四",
        年龄=30,
        身份="司机",
        背景介绍="给张三开车3年",
        杀人动机="拖欠工资",
        当晚时间线="昨晚9点送张三回家后就离开了",
        是否真凶=False
    )
    assert suspect.姓名 == "李四"
    assert suspect.是否真凶 == False

def test_clue():
    clue = Clue(
        id="c1",
        线索内容="带血的水果刀，上面有李四的指纹",
        线索类型="物证",
        **{"所属地点/所属人物": "书房书桌下"},
        是否关键线索=True
    )
    assert clue.线索内容 == "带血的水果刀，上面有李四的指纹"
    assert clue.所属地点_所属人物 == "书房书桌下"
    assert clue.是否关键线索 == True
