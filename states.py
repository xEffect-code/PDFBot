from aiogram.fsm.state import State, StatesGroup

class RequestForm(StatesGroup):
    company_name = State()
    site = State()
    material = State()
    pdf = State()
