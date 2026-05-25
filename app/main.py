import calendar
from datetime import datetime

from nicegui import ui
from sqlmodel import select

from app.database import create_db_and_tables, get_session
from app.models.task import Task
from app.models.category import Category
from app.models.user import User
from app.models.todo import Todo
from app.models.spiritual_item import SpiritualItem
from app.models.spiritual_check import SpiritualCheck


current_user = None
current_year = datetime.today().year
current_month = datetime.today().month


def today_text():
    return datetime.today().strftime('%d.%m.%Y')


def parse_task_date(date_text):
    try:
        return datetime.strptime(date_text, '%d.%m.%Y').date()
    except:
        return None


def get_category_icon(category):
    icons = {
        'Prüfung': '📝',
        'Payment': '💳',
        'Termin': '📅',
        'Work': '💼',
        'Family': '👨‍👩‍👧‍👦',
        'Sport': '🏃',
        'Shopping': '🛒',
        'Health': '🏥',
        'Personal': '⭐',
        'School': '🎓'
    }
    return icons.get(category, '📌')


def login():
    global current_user
    with get_session() as session:
        user = session.exec(
            select(User).where(
                User.username == login_username.value,
                User.password == login_password.value
            )
        ).first()

    if user:
        current_user = user
        ui.navigate.to('/')
    else:
        ui.notify('Invalid username or password', color='negative')


def register():
    if not register_username.value or not register_password.value:
        ui.notify('Please fill all fields', color='warning')
        return

    with get_session() as session:
        existing_user = session.exec(
            select(User).where(User.username == register_username.value)
        ).first()

        if existing_user:
            ui.notify('Username already exists', color='negative')
            return

        session.add(User(username=register_username.value,
                         password=register_password.value))
        session.commit()

    ui.notify('Registration successful')
    ui.navigate.to('/login')


def logout():
    global current_user
    current_user = None
    ui.navigate.to('/login')


def require_login():
    if current_user is None:
        ui.navigate.to('/login')
        return False
    return True


def get_categories():
    with get_session() as session:
        return session.exec(select(Category)).all()


def add_category():
    if not category_name_input.value:
        ui.notify('Please enter category name')
        return

    with get_session() as session:
        session.add(Category(name=category_name_input.value))
        session.commit()

    category_name_input.value = ''
    refresh_category_list()


def delete_category(category_id):
    with get_session() as session:
        category = session.get(Category, category_id)
        if category:
            session.delete(category)
            session.commit()

    refresh_category_list()


def refresh_category_list():
    category_container.clear()
    categories = get_categories()

    with category_container:
        if not categories:
            ui.label('No categories')
            return

        for category in categories:
            icon = get_category_icon(category.name)
            with ui.row().classes('items-center gap-4'):
                ui.label(f'{icon} {category.name}').classes('text-lg w-48')
                ui.button(
                    'Delete',
                    on_click=lambda c_id=category.id: delete_category(c_id)
                ).props('color=red')


def add_task():
    if not title_input.value:
        ui.notify('Enter task title')
        return

    if not category_select.value:
        ui.notify('Select category')
        return

    if not priority_select.value:
        ui.notify('Select priority')
        return

    with get_session() as session:
        session.add(
            Task(
                title=title_input.value,
                category=category_select.value,
                priority=priority_select.value,
                due_date=due_date.value,
                start_time=start_time_input.value,
                end_time=end_time_input.value,
                notes=notes_input.value,
                period='Task',
                completed=False,
                user_id=current_user.id
            )
        )
        session.commit()

    title_input.value = ''
    category_select.value = None
    priority_select.value = None
    due_date.value = ''
    start_time_input.value = ''
    end_time_input.value = ''
    notes_input.value = ''
    refresh_tasks()


def delete_task(task_id):
    with get_session() as session:
        task = session.get(Task, task_id)
        if task:
            session.delete(task)
            session.commit()

    refresh_tasks()


def toggle_task(task_id, value):
    with get_session() as session:
        task = session.get(Task, task_id)
        if task:
            task.completed = value
            session.add(task)
            session.commit()

    refresh_tasks()


def get_user_tasks():
    with get_session() as session:
        tasks = session.exec(
            select(Task).where(Task.user_id == current_user.id)
        ).all()

    tasks.sort(key=lambda t: parse_task_date(t.due_date) or datetime.max.date())
    return tasks


def refresh_tasks():
    task_container.clear()
    tasks = get_user_tasks()

    with task_container:
        if not tasks:
            ui.label('No tasks')
            return

        for task in tasks:
            icon = get_category_icon(task.category)

            with ui.card().classes('w-96'):
                ui.label(task.title).classes('text-xl font-bold')
                ui.label(f'Category: {icon} {task.category}')
                ui.label(f'Priority: {task.priority}')
                ui.label(f'Date: {task.due_date}')
                ui.label(f'Time: {task.start_time} - {task.end_time}')
                ui.label(f'Notes: {task.notes}')

                ui.checkbox(
                    'Completed',
                    value=task.completed,
                    on_change=lambda e, t_id=task.id: toggle_task(t_id, e.value)
                )

                ui.button(
                    'Delete',
                    on_click=lambda t_id=task.id: delete_task(t_id)
                ).props('color=red')


def add_todo():
    if not todo_input.value:
        ui.notify('Enter todo text')
        return

    with get_session() as session:
        session.add(
            Todo(
                title=todo_input.value,
                todo_date=today_text(),
                completed=False,
                user_id=current_user.id
            )
        )
        session.commit()

    todo_input.value = ''
    refresh_today_todos()


def toggle_todo(todo_id, value):
    with get_session() as session:
        todo = session.get(Todo, todo_id)
        if todo:
            todo.completed = value
            session.add(todo)
            session.commit()

    refresh_today_todos()


def delete_todo(todo_id):
    with get_session() as session:
        todo = session.get(Todo, todo_id)
        if todo:
            session.delete(todo)
            session.commit()

    refresh_today_todos()


def refresh_today_todos():
    todo_container.clear()

    with get_session() as session:
        todos = session.exec(
            select(Todo).where(
                Todo.user_id == current_user.id,
                Todo.todo_date == today_text()
            )
        ).all()

    with todo_container:
        if not todos:
            ui.label('No todos for today')
            return

        for todo in todos:
            with ui.row().classes('items-center gap-3'):
                ui.checkbox(
                    todo.title,
                    value=todo.completed,
                    on_change=lambda e, t_id=todo.id: toggle_todo(t_id, e.value)
                )
                ui.button(
                    'Delete',
                    on_click=lambda t_id=todo.id: delete_todo(t_id)
                ).props('color=red')


def spiritual_month_name(year, month):
    return f'{calendar.month_name[month]} {year}'


def get_spiritual_items():
    with get_session() as session:
        return session.exec(
            select(SpiritualItem).where(SpiritualItem.user_id == current_user.id)
        ).all()


def add_spiritual_item():
    if not spiritual_item_input.value:
        ui.notify('Please enter item name')
        return

    with get_session() as session:
        session.add(
            SpiritualItem(
                name=spiritual_item_input.value,
                user_id=current_user.id
            )
        )
        session.commit()

    spiritual_item_input.value = ''
    refresh_spiritual_table()


def update_spiritual_item(item_id, new_name):
    if not new_name:
        ui.notify('Item name cannot be empty', color='warning')
        return

    with get_session() as session:
        item = session.get(SpiritualItem, item_id)
        if item:
            item.name = new_name
            session.add(item)
            session.commit()

    refresh_spiritual_table()
    ui.notify('Item updated')


def edit_spiritual_item_dialog(item_id, old_name):
    with ui.dialog() as dialog, ui.card().classes('w-[600px]'):
        ui.label('Edit Evrad / Ezkar').classes('text-2xl font-bold')

        edit_input = ui.textarea(
            'Item name',
            value=old_name
        ).classes('w-full').props('autogrow')

        with ui.row().classes('gap-2'):
            ui.button(
                'Save',
                on_click=lambda: (
                    update_spiritual_item(item_id, edit_input.value),
                    dialog.close()
                )
            ).props('color=green')

            ui.button('Cancel', on_click=dialog.close)

    dialog.open()


def delete_spiritual_item(item_id):
    with get_session() as session:
        item = session.get(SpiritualItem, item_id)

        if item:
            checks = session.exec(
                select(SpiritualCheck).where(
                    SpiritualCheck.item_id == item_id,
                    SpiritualCheck.user_id == current_user.id
                )
            ).all()

            for check in checks:
                session.delete(check)

            session.delete(item)
            session.commit()

    refresh_spiritual_table()


def get_spiritual_check(item_id, year, month, day):
    with get_session() as session:
        return session.exec(
            select(SpiritualCheck).where(
                SpiritualCheck.item_id == item_id,
                SpiritualCheck.user_id == current_user.id,
                SpiritualCheck.year == year,
                SpiritualCheck.month == month,
                SpiritualCheck.day == day
            )
        ).first()


def is_spiritual_done(item_id, year, month, day):
    check = get_spiritual_check(item_id, year, month, day)
    return check.completed if check else False


def toggle_spiritual_check(item_id, year, month, day, value):
    with get_session() as session:
        check = session.exec(
            select(SpiritualCheck).where(
                SpiritualCheck.item_id == item_id,
                SpiritualCheck.user_id == current_user.id,
                SpiritualCheck.year == year,
                SpiritualCheck.month == month,
                SpiritualCheck.day == day
            )
        ).first()

        if check:
            check.completed = value
            session.add(check)
        else:
            session.add(
                SpiritualCheck(
                    item_id=item_id,
                    user_id=current_user.id,
                    year=year,
                    month=month,
                    day=day,
                    completed=value
                )
            )

        session.commit()


def previous_spiritual_month():
    global current_month, current_year
    current_month -= 1

    if current_month == 0:
        current_month = 12
        current_year -= 1

    refresh_spiritual_table()


def next_spiritual_month():
    global current_month, current_year
    current_month += 1

    if current_month == 13:
        current_month = 1
        current_year += 1

    refresh_spiritual_table()


def refresh_spiritual_table():
    spiritual_table_container.clear()

    items = get_spiritual_items()
    days_in_month = calendar.monthrange(current_year, current_month)[1]

    with spiritual_table_container:
        with ui.row().classes('items-center gap-4 mb-4'):
            ui.button('<', on_click=previous_spiritual_month)

            ui.label(
                spiritual_month_name(current_year, current_month)
            ).classes('text-2xl font-bold')

            ui.button('>', on_click=next_spiritual_month)

        if not items:
            ui.label('No Evrad / Ezkar items yet.')
            return

        table_style = (
            f'display: grid; '
            f'grid-template-columns: 360px repeat({days_in_month}, 52px) 170px; '
            f'width: max-content; '
            f'align-items: stretch;'
        )

        with ui.element('div').classes(
            'w-full max-h-[650px] overflow-auto border rounded-lg shadow'
        ):
            with ui.element('div').style(table_style):
                ui.label('Evrad-i Ezkar').classes(
                    'sticky left-0 z-20 bg-gray-200 font-bold '
                    'min-h-14 p-2 border whitespace-normal'
                )

                for day in range(1, days_in_month + 1):
                    weekday = calendar.weekday(current_year, current_month, day)
                    weekday_name = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'][weekday]

                    ui.label(f'{weekday_name}\n{day}').classes(
                        'bg-gray-200 font-bold text-center border '
                        'min-h-14 p-1 whitespace-pre-line'
                    )

                ui.label('Action').classes(
                    'bg-gray-200 font-bold text-center border min-h-14 p-2'
                )

                for item in items:
                    ui.label(item.name).classes(
                        'sticky left-0 z-10 bg-white border p-2 '
                        'w-full whitespace-normal break-words leading-snug'
                    )

                    for day in range(1, days_in_month + 1):
                        ui.checkbox(
                            value=is_spiritual_done(
                                item.id,
                                current_year,
                                current_month,
                                day
                            ),
                            on_change=lambda e, i_id=item.id, d=day:
                            toggle_spiritual_check(
                                i_id,
                                current_year,
                                current_month,
                                d,
                                e.value
                            )
                        ).classes(
                            'border flex items-center justify-center p-1'
                        )

                    with ui.row().classes(
                        'items-center gap-1 border p-1'
                    ):
                        ui.button(
                            'Edit',
                            on_click=lambda i_id=item.id, old_name=item.name:
                            edit_spiritual_item_dialog(i_id, old_name)
                        )

                        ui.button(
                            'Delete',
                            on_click=lambda i_id=item.id:
                            delete_spiritual_item(i_id)
                        ).props('color=red')


def previous_month():
    global current_month, current_year
    current_month -= 1

    if current_month == 0:
        current_month = 12
        current_year -= 1

    refresh_dashboard_calendar()


def next_month():
    global current_month, current_year
    current_month += 1

    if current_month == 13:
        current_month = 1
        current_year += 1

    refresh_dashboard_calendar()


def refresh_dashboard_calendar():
    calendar_container.clear()
    tasks = get_user_tasks()

    with calendar_container:
        with ui.row().classes('items-center gap-4'):
            ui.button('<', on_click=previous_month)

            ui.label(
                f'{calendar.month_name[current_month]} {current_year}'
            ).classes('text-xl font-bold')

            ui.button('>', on_click=next_month)

        weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

        with ui.grid(columns=7).classes('gap-2 w-full'):
            for day_name in weekdays:
                ui.label(day_name).classes('font-bold text-center')

            month_days = calendar.Calendar(firstweekday=0).monthdatescalendar(
                current_year,
                current_month
            )

            for week in month_days:
                for day in week:
                    matching_tasks = [
                        task for task in tasks
                        if parse_task_date(task.due_date) == day
                    ]

                    card_classes = 'w-20 h-20 border p-1'

                    if day.month != current_month:
                        card_classes += ' text-gray-400 bg-gray-100'

                    if matching_tasks:
                        card_classes += ' bg-red-100'

                    with ui.card().classes(card_classes):
                        ui.label(str(day.day)).classes('font-bold')

                        for task in matching_tasks:
                            ui.label('●').classes('text-red text-xl')

                        if matching_tasks:
                            with ui.tooltip():
                                for task in matching_tasks:
                                    icon = get_category_icon(task.category)

                                    ui.label(task.title)
                                    ui.label(f'{icon} {task.category}')
                                    ui.label(f'{task.start_time} - {task.end_time}')
                                    ui.label(task.notes)
                                    ui.separator()


def sidebar():
    with ui.card().classes('w-full min-h-[700px] p-4'):
        ui.label('Menu').classes('text-2xl font-bold')

        ui.button('Dashboard', on_click=lambda: ui.navigate.to('/'))
        ui.button('Tasks', on_click=lambda: ui.navigate.to('/tasks'))
        ui.button('Todo List', on_click=lambda: ui.navigate.to('/todo'))
        ui.button('Todo History', on_click=lambda: ui.navigate.to('/todo-history'))
        ui.button('Maneviyat', on_click=lambda: ui.navigate.to('/maneviyat'))
        ui.button('Maneviyat History', on_click=lambda: ui.navigate.to('/maneviyat-history'))
        ui.button('Completed Tasks', on_click=lambda: ui.navigate.to('/completed'))
        ui.button('Categories', on_click=lambda: ui.navigate.to('/categories'))
        ui.button('Logout', on_click=logout).props('color=red')


def user_label():
    ui.label(
        f'User: {current_user.username}'
    ).classes('absolute top-4 right-6 text-lg font-bold')


@ui.page('/login')
def login_page():
    global login_username, login_password

    with ui.column().classes('items-center w-full mt-32'):
        ui.label('TaskFlow Login').classes('text-4xl font-bold')

        login_username = ui.input('Username').classes('w-96')

        login_password = ui.input(
            'Password',
            password=True
        ).classes('w-96')

        ui.button('Login', on_click=login).classes('w-96 mt-4')

        ui.button(
            'Register',
            on_click=lambda: ui.navigate.to('/register')
        ).classes('w-96')


@ui.page('/register')
def register_page():
    global register_username, register_password

    with ui.column().classes('items-center w-full mt-32'):
        ui.label('Create Account').classes('text-4xl font-bold')

        register_username = ui.input('Username').classes('w-96')

        register_password = ui.input(
            'Password',
            password=True
        ).classes('w-96')

        ui.button('Register', on_click=register).classes('w-96 mt-4')


@ui.page('/')
def dashboard_page():
    if not require_login():
        return

    ui.label('TaskFlow Dashboard').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.element('div').classes(
        'grid grid-cols-[280px_1fr] gap-6 w-full p-4'
    ):
        sidebar()

        with ui.element('div').classes(
            'grid grid-cols-[700px_360px] gap-6 items-start'
        ):
            global calendar_container

            with ui.card().classes('p-4 w-full'):
                ui.label('Monthly Calendar').classes('text-2xl font-bold')
                calendar_container = ui.column().classes('mt-4 w-full')
                refresh_dashboard_calendar()

            with ui.column().classes('gap-6 w-full'):
                with ui.card().classes('p-4 w-full'):
                    ui.label('Urgent Tasks by Category').classes(
                        'text-2xl font-bold text-red'
                    )

                    urgent_tasks = [
                        task for task in get_user_tasks()
                        if task.priority == 'High' and not task.completed
                    ]

                    if not urgent_tasks:
                        ui.label('No urgent tasks')
                    else:
                        grouped_tasks = {}

                        for task in urgent_tasks:
                            grouped_tasks.setdefault(task.category, []).append(task)

                        for category, tasks in grouped_tasks.items():
                            icon = get_category_icon(category)

                            ui.label(f'{icon} {category}').classes(
                                'text-lg font-bold'
                            )

                            for task in tasks:
                                ui.label(
                                    f'⚠️ {task.title} | {task.due_date} | '
                                    f'{task.start_time} - {task.end_time}'
                                )

                with ui.card().classes('p-4 w-full'):
                    ui.label('Completed Tasks by Category').classes(
                        'text-2xl font-bold text-green'
                    )

                    completed_tasks = [
                        task for task in get_user_tasks()
                        if task.completed
                    ]

                    if not completed_tasks:
                        ui.label('No completed tasks')
                    else:
                        grouped_tasks = {}

                        for task in completed_tasks:
                            grouped_tasks.setdefault(task.category, []).append(task)

                        for category, tasks in grouped_tasks.items():
                            icon = get_category_icon(category)

                            ui.label(f'{icon} {category}').classes(
                                'text-lg font-bold'
                            )

                            for task in tasks:
                                ui.label(
                                    f'✅ {task.title} | {task.due_date} | '
                                    f'{task.start_time} - {task.end_time}'
                                )


@ui.page('/tasks')
def tasks_page():
    if not require_login():
        return

    ui.label('Tasks').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            global title_input, category_select, priority_select
            global due_date, start_time_input, end_time_input
            global notes_input, task_container

            ui.label('Add New Task').classes('text-2xl font-bold')

            title_input = ui.input('Task Title').classes('w-96')

            category_select = ui.select(
                [c.name for c in get_categories()],
                label='Category'
            ).classes('w-96')

            priority_select = ui.select(
                ['Low', 'Medium', 'High'],
                label='Priority'
            ).classes('w-96')

            due_date = ui.input('Due Date (20.06.2026)').classes('w-96')
            start_time_input = ui.input('Start Time (11:30)').classes('w-96')
            end_time_input = ui.input('End Time (12:30)').classes('w-96')
            notes_input = ui.textarea('Notes').classes('w-96')

            ui.button('Add Task', on_click=add_task).classes('mt-4')

            ui.separator()

            ui.label('Task List').classes('text-2xl font-bold')

            task_container = ui.column()
            refresh_tasks()


@ui.page('/todo')
def todo_page():
    if not require_login():
        return

    ui.label(f'Todo List - {today_text()}').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            global todo_input, todo_container

            ui.label('Today Todo List').classes('text-2xl font-bold')

            todo_input = ui.input('Todo title').classes('w-96')

            ui.button('Add Todo', on_click=add_todo).classes('mt-4')

            ui.separator()

            todo_container = ui.column()
            refresh_today_todos()


@ui.page('/todo-history')
def todo_history_page():
    if not require_login():
        return

    ui.label('Todo History').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):

            with get_session() as session:
                todos = session.exec(
                    select(Todo).where(Todo.user_id == current_user.id)
                ).all()

            if not todos:
                ui.label('No todo history')
                return

            grouped_todos = {}

            for todo in todos:
                grouped_todos.setdefault(todo.todo_date, []).append(todo)

            for date, items in grouped_todos.items():
                with ui.card().classes('w-96 p-4'):
                    ui.label(date).classes('text-xl font-bold')

                    for todo in items:
                        status = '✅' if todo.completed else '⬜'
                        ui.label(f'{status} {todo.title}')


@ui.page('/maneviyat')
def maneviyat_page():
    if not require_login():
        return

    ui.label('Maneviyat').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4 w-[calc(100vw-330px)]'):
            global spiritual_item_input
            global spiritual_table_container

            ui.label('Monthly Evrad-i Ezkar Table').classes(
                'text-2xl font-bold'
            )

            with ui.row().classes('items-center gap-3'):
                spiritual_item_input = ui.input(
                    'New Evrad / Ezkar item'
                ).classes('w-96')

                ui.button(
                    'Add Item',
                    on_click=add_spiritual_item
                )

            ui.separator()

            spiritual_table_container = ui.column().classes('w-full')
            refresh_spiritual_table()


@ui.page('/maneviyat-history')
def maneviyat_history_page():
    if not require_login():
        return

    ui.label('Maneviyat History').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):

            with get_session() as session:
                checks = session.exec(
                    select(SpiritualCheck).where(
                        SpiritualCheck.user_id == current_user.id
                    )
                ).all()

            if not checks:
                ui.label('No maneviyat history yet.')
                return

            grouped = {}

            for check in checks:
                key = f'{calendar.month_name[check.month]} {check.year}'
                grouped.setdefault(key, []).append(check)

            for month_name, month_checks in grouped.items():
                completed_count = sum(1 for c in month_checks if c.completed)

                with ui.card().classes('w-96 p-4'):
                    ui.label(month_name).classes('text-xl font-bold')
                    ui.label(f'Completed checks: {completed_count}')


@ui.page('/completed')
def completed_page():
    if not require_login():
        return

    ui.label('Completed Tasks').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            completed_tasks = [
                task for task in get_user_tasks()
                if task.completed
            ]

            if not completed_tasks:
                ui.label('No completed tasks')
                return

            for task in completed_tasks:
                icon = get_category_icon(task.category)

                with ui.card().classes('w-96'):
                    ui.label(task.title).classes('text-lg font-bold text-green')
                    ui.label(f'Category: {icon} {task.category}')
                    ui.label(f'Date: {task.due_date}')
                    ui.label(f'Time: {task.start_time} - {task.end_time}')
                    ui.label(f'Notes: {task.notes}')


@ui.page('/categories')
def categories_page():
    if not require_login():
        return

    ui.label('Category Management').classes('text-4xl font-bold')
    user_label()
    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            global category_name_input, category_container

            ui.label('Add New Category').classes('text-2xl font-bold')

            category_name_input = ui.input('Category Name').classes('w-96')

            ui.button('Add Category', on_click=add_category).classes('mt-4')

            ui.separator()

            ui.label('Category List').classes('text-2xl font-bold')

            category_container = ui.column()
            refresh_category_list()


create_db_and_tables()

ui.run(title='TaskFlow')