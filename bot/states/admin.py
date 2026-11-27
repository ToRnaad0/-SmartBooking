from aiogram.fsm.state import State, StatesGroup


class AdminServiceStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_price = State()
    waiting_for_duration = State()


class AdminEditServiceStates(StatesGroup):
    choosing_service = State()
    editing_name = State()
    editing_description = State()
    editing_price = State()
    editing_duration = State()

class AdminMasterStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_phone = State()

class AdminEditServiceStates(StatesGroup):
    choosing_service = State()

    # Вибір способу редагування
    choosing_action = State()

    # Редагування інформації
    editing_name = State()
    editing_description = State()
    editing_price = State()
    editing_duration = State()

    # Редагування майстрів
    choosing_masters = State()

class AdminMasterStatusStates(StatesGroup):
    choosing_master = State()

class AdminScheduleStates(StatesGroup):
    choosing_master = State()
    choosing_weekday = State()
    choosing_day_type = State()
    waiting_for_start_time = State()
    waiting_for_end_time = State()

class AdminAssignMastersStates(StatesGroup):
    choosing_service = State()
    choosing_masters = State()

class AdminDeleteServiceStates(StatesGroup):
    choosing_service = State()
    confirming_deletion = State()

class AdminDeleteMasterStates(StatesGroup):
    choosing_master = State()
    confirming_deletion = State()

class AdminEditMasterStates(StatesGroup):
    choosing_master = State()
    editing_name = State()
    editing_description = State()
    editing_phone = State()