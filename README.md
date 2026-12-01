
# SwimTracker — Python + Streamlit
# Установка: pip install streamlit pandas plotly
# Запуск: streamlit run main.py

from __future__ import annotations
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).resolve().parent / "swimtracker.db"

st.set_page_config(
    page_title="SwimTracker",
    page_icon="🏊",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: radial-gradient(
        ellipse at 80% 0%,
        #102b49 0%,
        #081321 48%,
        #07111e 100%
    );
    color: #edf5ff;
}
[data-testid="stSidebar"] {
    background: #091625;
    border-right: 1px solid #203a58;
}
.block-container {
    padding-top: 1.7rem;
    max-width: 1450px;
}
[data-testid="stMetric"] {
    background: linear-gradient(145deg,#142943,#0d1d31);
    border: 1px solid #294666;
    padding: 17px;
    border-radius: 15px;
}
[data-testid="stMetricLabel"] {
    color: #a9bfd9;
}
[data-testid="stMetricValue"] {
    color: #f2f8ff;
}
.stButton>button,
.stFormSubmitButton>button {
    border-radius: 10px;
    border: 1px solid #287cc0;
    background: linear-gradient(100deg,#1267b8,#168bd4);
    color: white;
}
[data-testid="stForm"] {
    background: #0d1d30;
    border: 1px solid #29415f;
    border-radius: 15px;
    padding: 18px;
}
.hero {
    padding: 28px 30px;
    border: 1px solid #28547c;
    border-radius: 20px;
    background: linear-gradient(
        105deg,
        rgba(5,18,34,.98),
        rgba(9,46,78,.88)
    );
    margin-bottom: 20px;
}
.hero small {
    color: #65caff;
    letter-spacing: .15em;
}
.hero h1 {
    font-size: 2.3rem;
    color: #f3f8ff;
}
.hero p {
    color: #c4d8ec;
}
</style>
""", unsafe_allow_html=True)

STYLES = [
    "Вольный стиль",
    "Брасс",
    "На спине",
    "Баттерфляй",
    "Комплекс",
    "Техника / упражнения"
]

FEELINGS = [
    "Отлично",
    "Хорошо",
    "Нормально",
    "Устал(а)"
]

POOLS = [
    "25 м",
    "50 м",
    "Открытая вода"
]


# ---------------- БАЗА ДАННЫХ ----------------

def connect():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS workouts(
            id INTEGER PRIMARY KEY,
            workout_date TEXT NOT NULL,
            distance_m INTEGER NOT NULL,
            duration_min INTEGER NOT NULL,
            style TEXT NOT NULL,
            pool TEXT NOT NULL,
            feeling TEXT NOT NULL,
            notes TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS results(
            id INTEGER PRIMARY KEY,
            result_date TEXT NOT NULL,
            distance_m INTEGER NOT NULL,
            time_seconds INTEGER NOT NULL,
            style TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS water_log(
            log_date TEXT PRIMARY KEY,
            glasses INTEGER NOT NULL DEFAULT 0
        );
        """)


def query(sql, params=()):
    with connect() as c:
        return pd.read_sql_query(sql, c, params=params)


def workouts():
    d = query(
        "SELECT * FROM workouts ORDER BY workout_date DESC, id DESC"
    )
    if not d.empty:
        d["workout_date"] = pd.to_datetime(d.workout_date)
    return d


def results():
    d = query(
        "SELECT * FROM results ORDER BY result_date DESC, id DESC"
    )
    if not d.empty:
        d["result_date"] = pd.to_datetime(d.result_date)
    return d


def fmt(sec):
    m, s = divmod(int(sec), 60)
    return f"{m}:{s:02d}"


def water(day):
    with connect() as c:
        r = c.execute(
            "SELECT glasses FROM water_log WHERE log_date=?",
            (day.isoformat(),)
        ).fetchone()
    return int(r[0]) if r else 0


def set_water(day, n):
    with connect() as c:
        c.execute("""
            INSERT INTO water_log VALUES(?,?)
            ON CONFLICT(log_date)
            DO UPDATE SET glasses=excluded.glasses
        """, (day.isoformat(), max(0, n)))


def chart_layout(fig, height=330):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dcecff",
        margin=dict(l=15, r=15, t=40, b=15),
        xaxis=dict(gridcolor="#203954"),
        yaxis=dict(gridcolor="#203954")
    )
    return fig


init_db()


# ---------------- БОКОВОЕ МЕНЮ ----------------

with st.sidebar:
    st.markdown("# 🏊 SwimTracker")
    st.caption("Твой дневник плавания")

    page = st.radio(
        "Навигация",
        [
            "Главная",
            "Тренировки",
            "Графики",
            "Результаты",
            "Календарь",
            "Питание"
        ],
        label_visibility="collapsed"
    )

    st.divider()
    st.caption("Личные записи хранятся в SQLite.")


w = workouts()
r = results()

total_m = int(w.distance_m.sum()) if not w.empty else 0
total_min = int(w.duration_min.sum()) if not w.empty else 0


# ---------------- ГЛАВНАЯ ----------------

if page == "Главная":

    st.markdown("""
    <div class='hero'>
        <small>SWIM SMARTER · SWIM STRONGER</small>
        <h1>Твой путь к водным вершинам</h1>
        <p>
        Записывай занятия, наблюдай за прогрессом
        и отмечай достижения — тренировка за тренировкой.
        </p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c, d = st.columns(4)

    a.metric("🏊 Тренировок", len(w))

    b.metric(
        "📍 Дистанция",
        f"{total_m:,} м".replace(",", " ")
    )

    c.metric(
        "⏱️ В бассейне",
        f"{total_min // 60} ч {total_min % 60} мин"
    )

    d.metric("🏆 Контрольных результатов", len(r))

    left, right = st.columns([1.6, 1])

    with left:
        st.subheader("📊 Последние тренировки")

        if w.empty:
            st.info(
                "Пока нет записей. Открой раздел "
                "«Тренировки», чтобы добавить первое занятие."
            )
        else:
            recent = w.head(8).sort_values("workout_date")

            fig = px.bar(
                recent,
                x="workout_date",
                y="distance_m",
                color="style",
                labels={
                    "workout_date": "Дата",
                    "distance_m": "Дистанция, м",
                    "style": "Стиль"
                }
            )

            st.plotly_chart(
                chart_layout(fig),
                use_container_width=True
            )

            st.dataframe(
                w.head(5)[[
                    "workout_date",
                    "distance_m",
                    "duration_min",
                    "style",
                    "feeling"
                ]].rename(columns={
                    "workout_date": "Дата",
                    "distance_m": "Метры",
                    "duration_min": "Минуты",
                    "style": "Стиль",
                    "feeling": "Самочувствие"
                }),
                hide_index=True,
                use_container_width=True
            )

    with right:
        st.subheader("🍎 Идеи питания")

        st.markdown("""
        **Завтрак** — каша, йогурт, ягоды и орехи.

        **Обед** — рис или паста, белковый продукт и овощи.

        **Перекус** — фрукт, йогурт или бутерброд.

        **Ужин** — рыба или бобовые, картофель и салат.
        """)

        st.divider()

        n = water(date.today())

        st.metric("💧 Стаканов отмечено сегодня", n)

        x, y = st.columns(2)

        if x.button("−", key="home_minus", use_container_width=True):
            set_water(date.today(), n - 1)
            st.rerun()

        if y.button("＋ Стакан", key="home_plus", use_container_width=True):
            set_water(date.today(), n + 1)
            st.rerun()

    st.caption(
        "Питание и вода — общие ориентиры, "
        "а не строгие нормы."
    )


# ---------------- ТРЕНИРОВКИ ----------------

elif page == "Тренировки":

    st.title("🥽 Тренировки")
    st.caption("Добавляй занятия и веди историю плавания.")

    with st.form("workout_form", clear_on_submit=True):

        a, b, c = st.columns(3)

        day = a.date_input("Дата", date.today())

        dist = b.number_input(
            "Дистанция, метры",
            1, 50000, 1000, 50
        )

        mins = c.number_input(
            "Продолжительность, минуты",
            1, 600, 30
        )

        a, b, c = st.columns(3)

        style = a.selectbox("Стиль", STYLES)
        pool = b.selectbox("Бассейн", POOLS)
        feel = c.selectbox("Самочувствие", FEELINGS)

        notes = st.text_area(
            "Заметки",
            placeholder="Что получилось? Над чем хочешь поработать?"
        )

        submitted = st.form_submit_button(
            "＋ Сохранить тренировку",
            use_container_width=True
        )

        if submitted:

            with connect() as con:
                con.execute("""
                    INSERT INTO workouts(
                        workout_date,
                        distance_m,
                        duration_min,
                        style,
                        pool,
                        feeling,
                        notes
                    )
                    VALUES(?,?,?,?,?,?,?)
                """, (
                    day.isoformat(),
                    int(dist),
                    int(mins),
                    style,
                    pool,
                    feel,
                    notes.strip()
                ))

            st.success("Тренировка сохранена!")
            st.rerun()

    st.subheader("История занятий")

    if w.empty:
        st.info("История пока пуста.")

    else:
        view = w.copy()
        view.workout_date = view.workout_date.dt.strftime("%d.%m.%Y")

        st.dataframe(
            view[[
                "id",
                "workout_date",
                "distance_m",
                "duration_min",
                "style",
                "pool",
                "feeling",
                "notes"
            ]].rename(columns={
                "id": "ID",
                "workout_date": "Дата",
                "distance_m": "Дистанция, м",
                "duration_min": "Минуты",
                "style": "Стиль",
                "pool": "Бассейн",
                "feeling": "Самочувствие",
                "notes": "Заметки"
            }),
            hide_index=True,
            use_container_width=True
        )

        with st.expander("Удалить ошибочную запись"):

            rid = st.number_input(
                "ID тренировки",
                min_value=1,
                step=1
            )

            if st.button("Удалить тренировку"):

                with connect() as con:
                    con.execute(
                        "DELETE FROM workouts WHERE id=?",
                        (int(rid),)
                    )

                st.rerun()


# ---------------- ГРАФИКИ ----------------

elif page == "Графики":

    st.title("📈 Аналитика прогресса")

    if w.empty:
        st.info("Добавь тренировки, чтобы увидеть графики.")

    else:

        fig = px.line(
            w.sort_values("workout_date"),
            x="workout_date",
            y="distance_m",
            markers=True,
            color="style",
            labels={
                "workout_date": "Дата",
                "distance_m": "Дистанция, м",
                "style": "Стиль"
            },
            title="Дистанция по тренировкам"
        )

        st.plotly_chart(
            chart_layout(fig, 390),
            use_container_width=True
        )

        by = w.groupby("style", as_index=False).distance_m.sum()

        fig = px.pie(
            by,
            names="style",
            values="distance_m",
            hole=.55,
            title="Дистанция по стилям"
        )

        st.plotly_chart(
            chart_layout(fig),
            use_container_width=True
        )

        a, b, c = st.columns(3)

        a.metric(
            "Средняя дистанция",
            f"{w.distance_m.mean():,.0f} м".replace(",", " ")
        )

        b.metric(
            "Самая длинная",
            f"{w.distance_m.max():,} м".replace(",", " ")
        )

        c.metric("Всего минут", total_min)


# ---------------- РЕЗУЛЬТАТЫ ----------------

elif page == "Результаты":

    st.title("🏆 Личные результаты")

    st.caption(
        "Записывай контрольные заплывы "
        "и сравнивай собственные результаты."
    )

    with st.form("result_form", clear_on_submit=True):

        a, b, c = st.columns(3)

        day = a.date_input(
            "Дата заплыва",
            date.today(),
            key="result_day"
        )

        dist = b.selectbox(
            "Дистанция",
            [50, 100, 200, 400, 800, 1500],
            format_func=lambda x: f"{x} м"
        )

        style = c.selectbox(
            "Стиль",
            STYLES[:5],
            key="result_style"
        )

        a, b = st.columns(2)

        mm = a.number_input("Минуты", 0, 99, 1)
        ss = b.number_input("Секунды", 0, 59, 30)

        submitted = st.form_submit_button(
            "＋ Добавить результат",
            use_container_width=True
        )

        if submitted:

            total = int(mm) * 60 + int(ss)

            if total <= 0:
                st.error("Укажи время больше нуля.")

            else:

                with connect() as con:
                    con.execute("""
                        INSERT INTO results(
                            result_date,
                            distance_m,
                            time_seconds,
                            style
                        )
                        VALUES(?,?,?,?,?)
                    """.replace("?,?,?,?,?", "?,?,?,?"), (
                        day.isoformat(),
                        int(dist),
                        total,
                        style
                    ))

                st.success("Результат добавлен!")
                st.rerun()

    if r.empty:
        st.info("Пока нет контрольных результатов.")

    else:

        for dist, group in r.groupby("distance_m"):
            st.metric(
                f"Лучшее время · {dist} м",
                fmt(group.time_seconds.min())
            )

        view = r.copy()
        view.result_date = view.result_date.dt.strftime("%d.%m.%Y")
        view["Время"] = view.time_seconds.apply(fmt)

        st.dataframe(
            view[[
                "id",
                "result_date",
                "distance_m",
                "Время",
                "style"
            ]].rename(columns={
                "id": "ID",
                "result_date": "Дата",
                "distance_m": "Дистанция, м",
                "style": "Стиль"
            }),
            hide_index=True,
            use_container_width=True
        )

        with st.expander("Удалить ошибочный результат"):

            rid = st.number_input(
                "ID результата",
                min_value=1,
                step=1,
                key="delete_result_id"
            )

            if st.button("Удалить результат"):

                with connect() as con:
                    con.execute(
                        "DELETE FROM results WHERE id=?",
                        (int(rid),)
                    )

                st.rerun()


# ---------------- КАЛЕНДАРЬ ----------------

elif page == "Календарь":

    st.title("🗓️ Календарь тренировок")

    chosen = st.date_input(
        "Выбери месяц",
        date.today().replace(day=1)
    )

    start = chosen.replace(day=1)

    end = (
        start.replace(day=28) + timedelta(days=4)
    ).replace(day=1) - timedelta(days=1)

    month = (
        w[
            (w.workout_date.dt.date >= start) &
            (w.workout_date.dt.date <= end)
        ]
        if not w.empty
        else pd.DataFrame()
    )

    if month.empty:

        st.info("В этом месяце тренировок пока нет.")

    else:

        daily = (
            month.groupby(month.workout_date.dt.date)
            .agg(
                Занятий=("id", "count"),
                Дистанция_м=("distance_m", "sum")
            )
            .reset_index(names="Дата")
        )

        st.dataframe(
            daily.rename(columns={
                "Дистанция_м": "Дистанция, м"
            }),
            hide_index=True,
            use_container_width=True
        )

        fig = px.bar(
            daily,
            x="Дата",
            y="Дистанция_м",
            labels={"Дистанция_м": "Дистанция, м"},
            title="Объём плавания по дням"
        )

        st.plotly_chart(
            chart_layout(fig),
            use_container_width=True
        )


# ---------------- ПИТАНИЕ ----------------

elif page == "Питание":

    st.title("🍎 Питание и восстановление")

    st.caption(
        "Идеи разнообразного рациона. Подбирай еду "
        "с учётом аппетита, самочувствия и потребностей."
    )

    meals = [
        ("🥣", "Завтрак", "Каша, йогурт, ягоды и орехи."),
        ("🍌", "Перекус", "Фрукт, тост или йогурт."),
        ("🍚", "Обед", "Рис, гречка или паста, белковый продукт и овощи."),
        ("🍓", "После тренировки", "Приём пищи или перекус с углеводами и белком."),
        ("🐟", "Ужин", "Рыба, тофу или бобовые, картофель и овощи."),
        ("💧", "Питьё", "Пей регулярно и учитывай жажду.")
    ]

    cols = st.columns(2)

    for i, (icon, title, desc) in enumerate(meals):

        with cols[i % 2]:
            st.markdown(f"### {icon} {title}\n{desc}")
            st.divider()

    st.subheader("Дневник воды")

    day = st.date_input(
        "Дата",
        date.today(),
        key="water_day"
    )

    n = water(day)

    st.metric("Отмечено стаканов", n)

    a, b = st.columns(2)

    if a.button("− Убрать стакан", use_container_width=True):
        set_water(day, n - 1)
        st.rerun()

    if b.button("＋ Добавить стакан", use_container_width=True):
        set_water(day, n + 1)
        st.rerun()

    st.info(
        "Дневник воды — личная отметка, а не обязательная цель."
    )


# ---------------- ПОДВАЛ ----------------

st.divider()

st.caption(
    "SwimTracker · Python + Streamlit + SQLite + Plotly"
)

st.caption(
    "База swimtracker.db создаётся автоматически "
    "рядом с приложением."
)
