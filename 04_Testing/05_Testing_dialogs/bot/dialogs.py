from typing import Any

from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram_dialog import Dialog, DialogManager, Window
from aiogram_dialog.widgets.input import MessageInput
from aiogram_dialog.widgets.kbd import Button, Cancel, Row
from aiogram_dialog.widgets.text import Const, Format


class OrderSG(StatesGroup):
    size = State()
    name = State()
    confirm = State()


SIZES = {"small": "маленькую", "big": "большую"}


async def on_size(callback: CallbackQuery, button: Button, manager: DialogManager):
    # id кнопки совпадает с ключом в SIZES
    manager.dialog_data["size"] = SIZES[button.widget_id]
    await manager.next()


async def on_name(message: Message, widget: MessageInput, manager: DialogManager):
    manager.dialog_data["name"] = message.text
    await manager.next()


async def get_order(dialog_manager: DialogManager, **kwargs: Any) -> dict[str, Any]:
    return dialog_manager.dialog_data


order_dialog = Dialog(
    Window(
        Const("Какую пиццу хотите?"),
        Row(
            Button(Const("Маленькую"), id="small", on_click=on_size),
            Button(Const("Большую"), id="big", on_click=on_size),
        ),
        Cancel(Const("Отмена")),
        state=OrderSG.size,
    ),
    Window(
        Const("Как вас зовут?"),
        MessageInput(on_name),
        state=OrderSG.name,
    ),
    Window(
        Format("{name}, готовим вам {size} пиццу!"),
        Cancel(Const("Готово")),
        state=OrderSG.confirm,
        getter=get_order,
    ),
)
