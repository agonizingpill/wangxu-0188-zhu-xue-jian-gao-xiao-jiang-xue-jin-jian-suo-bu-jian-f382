"""助学笺 · 高校奖学金检索与补件。按命令和资源名称注册业务入口。"""
from domain import announce_handler
from domain import enrol_handler
from domain import review_handler
from domain import find_handler
from domain import submit_handler

ACTIONS = {
    'announce': announce_handler,
    'enrol': enrol_handler,
    'review': review_handler,
    'find': find_handler,
    'submit': submit_handler,
}
TABLES = {module.TABLE: module.Model for module in ACTIONS.values()}
NAME = '助学笺 · 高校奖学金检索与补件'
