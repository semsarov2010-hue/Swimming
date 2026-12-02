
from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st


# =========================================================
# НАСТРОЙКИ
# =========================================================

DB_PATH = Path(__file__).resolve().parent / "swimtracker.db"

st.set_page_config(
    page_title="SwimTracker",
    page_icon="🏊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# ДИЗАЙН
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #07111f;
    --panel: #101f32;
    --panel2: #142941;
    --border: #203c55;
    --text: #edf8ff;
    --muted: #91a9bd;
    --cyan: #36dfd0;
    --blue: #3999ff;
}

html, body, [class*="css"] {
    font-family: 'Manrope', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 75% 0%, #123b50 0%, transparent 38%),
        linear-gradient(145deg, #07111f, #091827 65%, #071321);
    color: var(--text);
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background: #091827;
    border-right: 1px solid #1d354c;
}

[data-testid="stSidebar"] > div {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #a8bdcf;
}

h1, h2, h3 {
    color: #f1f8ff !important;
    letter-spacing: -0.035em;
}

h1 {
    font-weight: 800 !important;
}

p, label, .stCaption {
    color: #a9bfd1;
}

.hero {
    position: relative;
    overflow: hidden;
    padding: 35px;
    border-radius: 24px;
    border: 1px solid #24536a;
    background:
        radial-gradient(circle at 85% 25%, rgba(54,223,208,.18), transparent 30%),
        linear-gradient(120deg, #10253a, #12334b);
    margin-bottom: 24px;
}

.hero-tag {
    color: #56e7d9;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 3px;
    text-transform: uppercase;
}

.hero h1 {
    font-size: clamp(28px, 4vw, 43px);
    margin: 14px 0 8px;
}

.hero p {
    font-size: 14px;
    max-width: 620px;
    color: #bfd4e5;
    margin-bottom: 0;
}

.stat-card {
    background: linear-gradient(145deg, #142b42, #0d1d30);
    border: 1px solid #24445f;
    border-radius: 18px;
    padding: 19px 20px;
    min-height: 112px;
    margin-bottom: 12px;
}

.stat-label {
    font-size: 12px;
    color: #9bb4c9;
    margin-bottom: 10px;
}

.stat-value {
    font-size: 27px;
    font-weight: 800;
    color: #f4fbff;
    letter-spacing: -1px;
}

.stat-note {
    font-size: 11px;
    color: #55dcca;
    margin-top: 5px;
}

.section-card {
    background: rgba(16, 31, 50, .82);
    border: 1px solid #203c55;
    border-radius: 18px;
    padding: 21px;
    margin-bottom: 17px;
}

div[data-testid="stForm"] {
    background: #101f32;
    border: 1px solid #24445f;
    border-radius: 18px;
    padding: 22px;
}

.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(100deg, #087f91, #16b7aa);
    color: #04151e;
    border: 0;
    border-radius: 11px;
    font-weight: 800;
    min-height: 43px;
    transition: .2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: linear-gradient(100deg, #16b7aa, #45e6d6);
    color: #04151e;
    border: 0;
    transform: translateY(-1px);
}

.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stSelectbox div[data-baseweb="select"] {
    background: #0b1b2c;
    border-color: #294761;
    border-radius: 10px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}

.stTabs [data-baseweb="tab"] {
    background: #102238;
    border-radius: 10px;
    padding: 10px 18px;
}

.stTabs [aria-selected="true"] {
    background: #164052 !important;
    color: #55e4d4 !important;
}

[data-testid="stMetric"] {
    background: #12263b;
    border: 1px solid #24445f;
    border-radius: 15px;
    padding: 15px;
}

[data-testid="stMetricLabel"] {
    color: #a9bfd1;
}

[data-testid="stMetricValue"] {
    color: #f4fbff;
}

[data-testid="stDataFrame"] {
    border: 1px solid #24445f;
    border-radius: 12px;
    overflow: hidden;
}

hr {
    border-color: #203c55;
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}

footer {
    visibility: hidden;
}

#MainMenu {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# ДАННЫЕ И БАЗА
# =========================================================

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


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.executescript("""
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
    with connect() as con:
        return pd.read_sql_query(sql, con, params=params)


def get_workouts():
    data = query(
        "SELECT * FROM workouts ORDER BY workout_date DESC, id DESC"
    )
    if not data.empty:
        data["workout_date"] = pd.to_datetime(data["workout_date"])
    return data


def get_results():
    data = query(
        "SELECT * FROM results ORDER BY result_date DESC, id DESC"
    )
    if not data.empty:
        data["result_date"] = pd.to_datetime(data["result_date"])
    return data


def get_water(day):
    with connect() as con:
        row = con.execute(
            "SELECT glasses FROM water_log WHERE log_date=?",
            (day.isoformat(),)
        ).fetchone()
    return int(row[0]) if row else 0


def set_water(day, amount):
    with connect() as con:
        con.execute("""
            INSERT INTO water_log(log_date, glasses)
            VALUES (?, ?)
            ON CONFLICT(log_date)
            DO UPDATE SET glasses=excluded.glasses
        """, (day.isoformat(), max(0, amount)))


def format_time(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes}:{seconds:02d}"


def stat_card(label, value, note=""):
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">{label}</div>
        <div class="stat-value">{value}</div>
        <div class="stat-note">{note}</div>
    </div>
    """, unsafe_allow_html=True)


def section_title(title, subtitle=None):
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)


init_db()

w = get_workouts()
r = get_results()

total_distance = int(w["distance_m"].sum()) if not w.empty else 0
total_minutes = int(w["duration_min"].sum()) if not w.empty else 0


# =========================================================
# БОКОВОЕ МЕНЮ
# =========================================================

with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 20px;">
        <div style="font-size:30px;">🏊</div>
        <div style="font-size:22px;font-weight:800;color:#effaff;">
            SwimTracker
        </div>
        <div style="font-size:12px;color:#7f9bb2;">
            Твой спортивный дневник
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### МЕНЮ")

    page = st.radio(
        "Разделы",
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

    st.markdown("""
    <div style="
        background:#10263a;
        border:1px solid #23445e;
        border-radius:13px;
        padding:13px;
        font-size:12px;
        color:#9bb4c9;">
        <span style="color:#42dfd0;font-weight:800;">●</span>
        Данные сохраняются локально в SQLite
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# ГЛАВНАЯ
# =========================================================

if page == "Главная":

    st.markdown("""
    <div class="hero">
        <div class="hero-tag">SWIM SMARTER · SWIM STRONGER</div>
        <h1>Твой путь к водным вершинам</h1>
        <p>
            Следи за тренировками, анализируй результаты
            и отмечай свой прогресс. Каждый заплыв имеет значение.
        </p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c, d = st.columns(4)

    with a:
        stat_card("🏊 ТРЕНИРОВКИ", len(w), "Всего занятий")

    with b:
        stat_card(
            "📍 ДИСТАНЦИЯ",
            f"{total_distance:,} м".replace(",", " "),
            "Общий километраж"
        )

    with c:
        stat_card(
            "⏱️ ВРЕМЯ В БАССЕЙНЕ",
            f"{total_minutes // 60} ч {total_minutes % 60} мин",
            "Общее время занятий"
        )

    with d:
        stat_card("🏆 РЕЗУЛЬТАТЫ", len(r), "Контрольных заплывов")

    left, right = st.columns([1.65, 1])

    with left:
        section_title("Последние тренировки", "Твоя активность")

        if w.empty:
            st.info(
                "Пока нет тренировок. Перейди в раздел «Тренировки» "
                "и добавь первое занятие."
            )
        else:
            recent = w.head(8).copy()
            recent["Дата"] = recent["workout_date"].dt.strftime("%d.%m")
            recent = recent.sort_values("workout_date")

            st.bar_chart(
                recent.set_index("Дата")["distance_m"],
                color="#36cfc2",
                height=250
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
                }).assign(
                    Дата=lambda x: x["Дата"].dt.strftime("%d.%m.%Y")
                ),
                hide_index=True,
                use_container_width=True
            )

    with right:
        section_title("Питание и восстановление")

        st.markdown("""
        <div class="section-card">
            <h4>🥣 Завтрак</h4>
            <p>Каша, йогурт, ягоды и орехи.</p>
            <hr>
            <h4>🍚 Обед</h4>
            <p>Рис, паста, белковый продукт и овощи.</p>
            <hr>
            <h4>🍌 Перекус</h4>
            <p>Фрукт, йогурт или бутерброд.</p>
            <hr>
            <h4>🐟 Ужин</h4>
            <p>Рыба или бобовые, картофель и салат.</p>
        </div>
        """, unsafe_allow_html=True)

        section_title("Вода сегодня")

        amount = get_water(date.today())
        st.metric("Отмечено стаканов", amount)

        x, y = st.columns(2)

        if x.button("−", key="home_minus", use_container_width=True):
            set_water(date.today(), amount - 1)
            st.rerun()

        if y.button("＋ Стакан", key="home_plus", use_container_width=True):
            set_water(date.today(), amount + 1)
            st.rerun()


# =========================================================
# ТРЕНИРОВКИ
# =========================================================

elif page == "Тренировки":

    st.title("🥽 Тренировки")
    st.caption("Записывай занятия и сохраняй историю плавания.")

    with st.form("workout_form", clear_on_submit=True):

        a, b, c = st.columns(3)

        day = a.date_input("Дата", date.today())

        distance = b.number_input(
            "Дистанция, метры",
            min_value=1,
            max_value=50000,
            value=1000,
            step=50
        )

        duration = c.number_input(
            "Продолжительность, минуты",
            min_value=1,
            max_value=600,
            value=30
        )

        a, b, c = st.columns(3)

        style = a.selectbox("Стиль плавания", STYLES)
        pool = b.selectbox("Бассейн", POOLS)
        feeling = c.selectbox("Самочувствие", FEELINGS)

        notes = st.text_area(
            "Заметки",
            placeholder="Что получилось? Что хотелось бы отметить?"
        )

        submitted = st.form_submit_button(
            "＋ Сохранить тренировку",
            use_container_width=True
        )

        if submitted:
            with connect() as con:
                con.execute("""
                    INSERT INTO workouts(
                        workout_date, distance_m, duration_min,
                        style, pool, feeling, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    day.isoformat(),
                    int(distance),
                    int(duration),
                    style,
                    pool,
                    feeling,
                    notes.strip()
                ))

            st.success("Тренировка сохранена!")
            st.rerun()

    st.divider()
    section_title("История занятий")

    if w.empty:
        st.info("История пока пуста.")
    else:
        view = w.copy()
        view["workout_date"] = view["workout_date"].dt.strftime("%d.%m.%Y")

        st.dataframe(
            view[[
                "id", "workout_date", "distance_m",
                "duration_min", "style", "pool",
                "feeling", "notes"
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
                step=1,
                key="delete_workout_id"
            )

            if st.button("Удалить тренировку"):
                with connect() as con:
                    con.execute(
                        "DELETE FROM workouts WHERE id=?",
                        (int(rid),)
                    )
                st.success("Запись удалена.")
                st.rerun()


# =========================================================
# ГРАФИКИ
# =========================================================

elif page == "Графики":

    st.title("📈 Аналитика прогресса")
    st.caption("Смотри, как меняется объём твоих занятий.")

    if w.empty:
        st.info("Добавь тренировки, чтобы увидеть графики.")
    else:
        ordered = w.sort_values("workout_date").copy()
        ordered["Дата"] = ordered["workout_date"].dt.strftime("%d.%m.%Y")

        section_title("Дистанция по тренировкам")

        st.line_chart(
            ordered.set_index("Дата")["distance_m"],
            color="#36cfc2",
            height=330
        )

        section_title("Дистанция по стилям")

        by_style = (
            w.groupby("style")["distance_m"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(
            by_style,
            color="#3999ff",
            height=280
        )

        a, b, c = st.columns(3)

        with a:
            stat_card(
                "СРЕДНЯЯ ДИСТАНЦИЯ",
                f"{w.distance_m.mean():,.0f} м".replace(",", " "),
                "На одну тренировку"
            )

        with b:
            stat_card(
                "САМАЯ ДЛИННАЯ",
                f"{w.distance_m.max():,} м".replace(",", " "),
                "За одно занятие"
            )

        with c:
            stat_card(
                "ОБЩЕЕ ВРЕМЯ",
                f"{total_minutes} мин",
                "Все тренировки"
            )


# =========================================================
# РЕЗУЛЬТАТЫ
# =========================================================

elif page == "Результаты":

    st.title("🏆 Личные результаты")
    st.caption("Записывай контрольные заплывы и сравнивай свои времена.")

    with st.form("result_form", clear_on_submit=True):

        a, b, c = st.columns(3)

        day = a.date_input(
            "Дата заплыва",
            date.today(),
            key="result_day"
        )

        distance = b.selectbox(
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

        minutes = a.number_input("Минуты", 0, 99, 1)
        seconds = b.number_input("Секунды", 0, 59, 30)

        submitted = st.form_submit_button(
            "＋ Добавить результат",
            use_container_width=True
        )

        if submitted:
            total_seconds = int(minutes) * 60 + int(seconds)

            if total_seconds <= 0:
                st.error("Укажи время больше нуля.")
            else:
                with connect() as con:
                    con.execute("""
                        INSERT INTO results(
                            result_date, distance_m,
                            time_seconds, style
                        )
                        VALUES (?, ?, ?, ?)
                    """, (
                        day.isoformat(),
                        int(distance),
                        total_seconds,
                        style
                    ))

                st.success("Результат добавлен!")
                st.rerun()

    st.divider()

    if r.empty:
        st.info("Пока нет контрольных результатов.")
    else:
        section_title("Лучшие времена")

        distances = sorted(r["distance_m"].unique())

        cols = st.columns(min(len(distances), 3))

        for i, dist in enumerate(distances):
            best = r[r["distance_m"] == dist]["time_seconds"].min()
            with cols[i % len(cols)]:
                stat_card(
                    f"ЛУЧШЕЕ ВРЕМЯ · {dist} М",
                    format_time(best),
                    "Твой лучший результат"
                )

        view = r.copy()
        view["result_date"] = view["result_date"].dt.strftime("%d.%m.%Y")
        view["Время"] = view["time_seconds"].apply(format_time)

        st.dataframe(
            view[[
                "id", "result_date", "distance_m", "Время", "style"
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
                st.success("Результат удалён.")
                st.rerun()


# =========================================================
# КАЛЕНДАРЬ
# =========================================================

elif page == "Календарь":

    st.title("🗓️ Календарь тренировок")
    st.caption("История занятий по месяцам.")

    chosen = st.date_input(
        "Выбери месяц",
        date.today().replace(day=1)
    )

    start = chosen.replace(day=1)

    end = (
        start.replace(day=28) + timedelta(days=4)
    ).replace(day=1) - timedelta(days=1)

    if w.empty:
        month = pd.DataFrame()
    else:
        month = w[
            (w["workout_date"].dt.date >= start) &
            (w["workout_date"].dt.date <= end)
        ]

    if month.empty:
        st.info("В этом месяце тренировок пока нет.")
    else:
        daily = (
            month.groupby(month["workout_date"].dt.date)
            .agg(
                Занятий=("id", "count"),
                Дистанция=("distance_m", "sum")
            )
            .reset_index()
        )

        daily = daily.rename(columns={"workout_date": "Дата"})

        st.dataframe(
            daily.rename(columns={
                "workout_date": "Дата",
                "Дистанция": "Дистанция, м"
            }),
            hide_index=True,
            use_container_width=True
        )

        section_title("Объём плавания по дням")

        chart_data = daily.copy()
        chart_data["Дата"] = chart_data["workout_date"].astype(str)

        st.bar_chart(
            chart_data.set_index("Дата")["Дистанция"],
            color="#36cfc2",
            height=300
        )


# =========================================================
# ПИТАНИЕ И ВОССТАНОВЛЕНИЕ
# =========================================================

elif page == "Питание":

    st.title("🍎 Питание и восстановление")
    st.caption("Идеи разнообразного питания и личные отметки воды.")

    meals = [
        ("🥣", "Завтрак", "Каша, йогурт, ягоды и орехи."),
        ("🍌", "Перекус", "Фрукт, тост или йогурт."),
        ("🍚", "Обед", "Рис, гречка или паста, белковый продукт и овощи."),
        ("🍓", "После тренировки", "Полноценный приём пищи или перекус."),
        ("🐟", "Ужин", "Рыба, тофу или бобовые, картофель и овощи."),
        ("💧", "Питьё", "Пей регулярно и ориентируйся на жажду.")
    ]

    cols = st.columns(2)

    for i, (icon, title, description) in enumerate(meals):
        with cols[i % 2]:
            st.markdown(f"""
            <div class="section-card">
                <div style="font-size:25px;">{icon}</div>
                <h3 style="font-size:18px;">{title}</h3>
                <p>{description}</p>
            </div>
            """, unsafe_allow_html=True)

    st.divider()
    section_title("Дневник воды")

    day = st.date_input(
        "Дата",
        date.today(),
        key="water_day"
    )

    amount = get_water(day)

    st.metric("Отмечено стаканов", amount)

    a, b = st.columns(2)

    if a.button("− Убрать стакан", use_container_width=True):
        set_water(day, amount - 1)
        st.rerun()

    if b.button("＋ Добавить стакан", use_container_width=True):
        set_water(day, amount + 1)
        st.rerun()

    st.info("Дневник воды — личная отметка, а не обязательная цель.")


# =========================================================
# ПОДВАЛ
# =========================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:15px;color:#7894aa;font-size:12px;">
    🏊 <b style="color:#43d8cc;">SwimTracker</b>
    · Твой дневник плавания
    <br><br>
    Python · Streamlit · SQLite
</div>
""", unsafe_allow_html=True)
