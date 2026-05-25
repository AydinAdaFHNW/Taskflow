import calendar
from datetime import datetime

from nicegui import ui
from sqlmodel import select

from app.database import create_db_and_tables, get_session
from app.models.task import Task
from app.models.category import Category


current_year = datetime.today().year
current_month = datetime.today().month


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
            with ui.row().classes('items-center gap-4'):
                ui.label(category.name).classes('text-lg w-48')
                ui.button(
                    'Delete',
                    on_click=lambda c_id=category.id: delete_category(c_id)
                ).props('color=red')


def add_task(period):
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
                period=period,
                completed=False
            )
        )
        session.commit()

    title_input.value = ''
    category_select.value = None
    priority_select.value = None
    due_date.value = ''

    refresh_tasks(period)


def delete_task(task_id, period):
    with get_session() as session:
        task = session.get(Task, task_id)
        if task:
            session.delete(task)
            session.commit()

    refresh_tasks(period)


def toggle_task(task_id, value, period):
    with get_session() as session:
        task = session.get(Task, task_id)
        if task:
            task.completed = value
            session.add(task)
            session.commit()

    refresh_tasks(period)


def get_priority_color(priority):
    if priority == 'High':
        return 'red'
    if priority == 'Medium':
        return 'orange'
    return 'green'


def refresh_tasks(period):
    task_container.clear()

    with get_session() as session:
        tasks = session.exec(
            select(Task).where(Task.period == period)
        ).all()

    with task_container:
        if not tasks:
            ui.label('No tasks')
            return

        for task in tasks:
            color = get_priority_color(task.priority)

            with ui.card().classes('w-96'):
                ui.label(task.title).classes(
                    f'text-xl font-bold text-{color}'
                )
                ui.label(f'Category: {task.category}')
                ui.label(f'Priority: {task.priority}')
                ui.label(f'Due Date: {task.due_date}')

                ui.checkbox(
                    'Completed',
                    value=task.completed,
                    on_change=lambda e, t_id=task.id, p=period:
                    toggle_task(t_id, e.value, p)
                )

                ui.button(
                    'Delete',
                    on_click=lambda t_id=task.id, p=period:
                    delete_task(t_id, p)
                ).props('color=red')


def parse_task_date(date_text):
    try:
        return datetime.strptime(date_text, '%d.%m.%Y').date()
    except:
        return None


def get_tasks_by_calendar_view(view_type):
    with get_session() as session:
        return session.exec(
            select(Task).where(Task.period == view_type)
        ).all()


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

    selected_view = calendar_view_select.value
    today = datetime.today()
    tasks = get_tasks_by_calendar_view(selected_view)

    with calendar_container:

        if selected_view == 'Monthly':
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
                        matching_tasks = []

                        for task in tasks:
                            task_date = parse_task_date(task.due_date)
                            if task_date == day:
                                matching_tasks.append(task)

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
                                        ui.label(task.title)
                                        ui.label(f'Category: {task.category}')
                                        ui.label(f'Priority: {task.priority}')
                                        ui.label(f'Date: {task.due_date}')
                                        ui.separator()

        elif selected_view == 'Weekly':
            ui.label('Weekly Calendar').classes('text-xl font-bold')

            week_days = [
                today.date().fromordinal(today.date().toordinal() + i)
                for i in range(7)
            ]

            with ui.grid(columns=7).classes('gap-2 w-full'):
                for day in week_days:
                    day_tasks = []

                    for task in tasks:
                        task_date = parse_task_date(task.due_date)
                        if task_date == day:
                            day_tasks.append(task)

                    card_classes = 'w-20 h-24 border p-1'

                    if day_tasks:
                        card_classes += ' bg-red-100'

                    with ui.card().classes(card_classes):
                        ui.label(day.strftime('%a')).classes('font-bold')
                        ui.label(day.strftime('%d.%m'))

                        for task in day_tasks:
                            ui.label('●').classes('text-red text-xl')

                        if day_tasks:
                            with ui.tooltip():
                                for task in day_tasks:
                                    ui.label(task.title)
                                    ui.label(f'Category: {task.category}')
                                    ui.label(f'Priority: {task.priority}')

        elif selected_view == 'Daily':
            ui.label(today.strftime('%d.%m.%Y')).classes('text-xl font-bold')

            daily_tasks = []

            for task in tasks:
                task_date = parse_task_date(task.due_date)
                if task_date == today.date():
                    daily_tasks.append(task)

            if not daily_tasks:
                ui.label('No tasks today')

            for task in daily_tasks:
                with ui.card().classes('w-full bg-red-100'):
                    ui.label(task.title).classes('text-lg font-bold')
                    ui.label(f'Category: {task.category}')
                    ui.label(f'Priority: {task.priority}')

        elif selected_view == 'Yearly':
            ui.label(str(today.year)).classes('text-xl font-bold')

            with ui.grid(columns=4).classes('gap-2'):
                for month in range(1, 13):
                    month_tasks = []

                    for task in tasks:
                        task_date = parse_task_date(task.due_date)
                        if task_date and task_date.month == month:
                            month_tasks.append(task)

                    card_classes = 'w-28 h-24 border p-2'

                    if month_tasks:
                        card_classes += ' bg-red-100'

                    with ui.card().classes(card_classes):
                        ui.label(calendar.month_abbr[month]).classes('font-bold')
                        ui.label(f'{len(month_tasks)} tasks')

                        if month_tasks:
                            with ui.tooltip():
                                for task in month_tasks:
                                    ui.label(f'{task.due_date}: {task.title}')


def sidebar():
    with ui.card().classes('w-full min-h-[700px] p-4'):
        ui.label('Menu').classes('text-2xl font-bold')

        ui.button('Dashboard', on_click=lambda: ui.navigate.to('/'))
        ui.button('Daily Tasks', on_click=lambda: ui.navigate.to('/daily'))
        ui.button('Weekly Tasks', on_click=lambda: ui.navigate.to('/weekly'))
        ui.button('Monthly Tasks', on_click=lambda: ui.navigate.to('/monthly'))
        ui.button('Yearly Tasks', on_click=lambda: ui.navigate.to('/yearly'))
        ui.button('Completed Tasks', on_click=lambda: ui.navigate.to('/completed'))
        ui.button('Categories', on_click=lambda: ui.navigate.to('/categories'))


@ui.page('/')
def dashboard_page():
    ui.label('TaskFlow Dashboard').classes(
        'text-4xl font-bold text-center w-full'
    )

    ui.separator()

    with ui.element('div').classes(
        'grid grid-cols-[280px_1fr] gap-6 w-full p-4'
    ):
        sidebar()

        with ui.element('div').classes(
            'grid grid-cols-[700px_360px] gap-6 items-start'
        ):
            global calendar_view_select
            global calendar_container

            with ui.card().classes('p-4 w-full'):
                ui.label('Calendar').classes('text-2xl font-bold')

                calendar_view_select = ui.select(
                    ['Daily', 'Weekly', 'Monthly', 'Yearly'],
                    label='Calendar View',
                    value='Monthly',
                    on_change=lambda e: refresh_dashboard_calendar()
                ).classes('w-full')

                calendar_container = ui.column().classes('mt-4 w-full')
                refresh_dashboard_calendar()

            with ui.column().classes('gap-6 w-full'):

                with ui.card().classes('p-4 w-full'):
                    ui.label('Urgent Tasks').classes(
                        'text-2xl font-bold text-red'
                    )

                    with get_session() as session:
                        urgent_tasks = session.exec(
                            select(Task).where(
                                Task.priority == 'High',
                                Task.completed == False
                            )
                        ).all()

                    if not urgent_tasks:
                        ui.label('No urgent tasks')
                    else:
                        for task in urgent_tasks:
                            ui.label(f'⚠️ {task.title}').classes(
                                'text-lg font-bold'
                            )
                            ui.label(f'{task.period} | {task.due_date}')

                with ui.card().classes('p-4 w-full'):
                    ui.label('Completed Tasks by Category').classes(
                        'text-2xl font-bold text-green'
                    )

                    with get_session() as session:
                        completed_tasks = session.exec(
                            select(Task).where(Task.completed == True)
                        ).all()

                    if not completed_tasks:
                        ui.label('No completed tasks')
                    else:
                        grouped_tasks = {}

                        for task in completed_tasks:
                            if task.category not in grouped_tasks:
                                grouped_tasks[task.category] = []

                            grouped_tasks[task.category].append(task)

                        for category, tasks in grouped_tasks.items():
                            ui.label(category).classes('text-lg font-bold')

                            for task in tasks:
                                ui.label(f'✅ {task.title} | {task.due_date}')


def task_page(period):
    ui.label(f'{period} Tasks').classes(
        'text-4xl font-bold text-center w-full'
    )

    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            global title_input
            global category_select
            global priority_select
            global due_date
            global task_container

            ui.label('Add New Task').classes('text-2xl font-bold')

            title_input = ui.input('Task Title').classes('w-96')

            categories = get_categories()

            category_select = ui.select(
                [c.name for c in categories],
                label='Category'
            ).classes('w-96')

            priority_select = ui.select(
                ['Low', 'Medium', 'High'],
                label='Priority'
            ).classes('w-96')

            due_date = ui.input('Due Date (20.06.2026)').classes('w-96')

            ui.button(
                'Add Task',
                on_click=lambda: add_task(period)
            ).classes('mt-4')

            ui.separator()

            ui.label('Task List').classes('text-2xl font-bold')

            task_container = ui.column()
            refresh_tasks(period)


@ui.page('/daily')
def daily_page():
    task_page('Daily')


@ui.page('/weekly')
def weekly_page():
    task_page('Weekly')


@ui.page('/monthly')
def monthly_page():
    task_page('Monthly')


@ui.page('/yearly')
def yearly_page():
    task_page('Yearly')


@ui.page('/completed')
def completed_page():
    ui.label('Completed Tasks').classes(
        'text-4xl font-bold text-center w-full'
    )

    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            with get_session() as session:
                tasks = session.exec(
                    select(Task).where(Task.completed == True)
                ).all()

            if not tasks:
                ui.label('No completed tasks')

            for task in tasks:
                with ui.card().classes('w-96'):
                    ui.label(task.title).classes(
                        'text-lg font-bold text-green'
                    )
                    ui.label(f'Category: {task.category}')
                    ui.label(f'Period: {task.period}')
                    ui.label(f'Due Date: {task.due_date}')


@ui.page('/categories')
def categories_page():
    ui.label('Category Management').classes(
        'text-4xl font-bold text-center w-full'
    )

    ui.separator()

    with ui.row().classes('w-full items-start'):
        with ui.column().classes('w-64'):
            sidebar()

        with ui.column().classes('p-4'):
            global category_name_input
            global category_container

            ui.label('Add New Category').classes('text-2xl font-bold')

            category_name_input = ui.input('Category Name').classes('w-96')

            ui.button(
                'Add Category',
                on_click=add_category
            ).classes('mt-4')

            ui.separator()

            ui.label('Category List').classes('text-2xl font-bold')

            category_container = ui.column()
            refresh_category_list()


create_db_and_tables()

ui.run(title='TaskFlow')