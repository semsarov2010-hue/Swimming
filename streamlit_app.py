
from __future__ import annotations

import sqlite3
import calendar
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# =========================================================
# НАСТРОЙКИ И БАЗА ДАННЫХ
# =========================================================

DB_PATH = Path(__file__).resolve().parent / "swimtracker.db"

st.set_page_config(
    page_title="SwimTracker",
    page_icon="🏊",
    layout="wide",
    initial_sidebar_state="expanded"
)

STYLES = [
    "Вольный стиль", "Брасс", "На спине",
    "Баттерфляй", "Комплекс", "Техника / упражнения"
]

FEELINGS = ["Отлично", "Хорошо", "Нормально", "Устал(а)"]
POOLS = ["25 м", "50 м", "Открытая вода"]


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

        CREATE TABLE IF NOT EXISTS training_plans(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_date TEXT NOT NULL,
            title TEXT NOT NULL,
            workout_type TEXT NOT NULL,
            duration_min INTEGER NOT NULL,
            distance_m INTEGER NOT NULL,
            notes TEXT DEFAULT '',
            completed INTEGER NOT NULL DEFAULT 0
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

def get_plans():
    data = query(
        "SELECT * FROM training_plans ORDER BY plan_date ASC, id ASC"
    )
    if not data.empty:
        data["plan_date"] = pd.to_datetime(data["plan_date"])
    return data


def add_plan(day, title, workout_type, duration, distance, notes):
    with connect() as con:
        con.execute("""
            INSERT INTO training_plans(
                plan_date, title, workout_type,
                duration_min, distance_m, notes
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            day.isoformat(),
            title,
            workout_type,
            int(duration),
            int(distance),
            notes.strip()
        ))


def complete_plan(plan_id):
    with connect() as con:
        con.execute("""
            UPDATE training_plans
            SET completed = 1
            WHERE id = ?
        """, (int(plan_id),))


def delete_plan(plan_id):
    with connect() as con:
        con.execute(
            "DELETE FROM training_plans WHERE id = ?",
            (int(plan_id),)
        )



# =========================================================
# НОВЫЙ ДИЗАЙН
# =========================================================


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #071321;
    --panel: #102238;
    --panel-light: #162d45;
    --border: rgba(112, 165, 194, .18);
    --text: #f2f8fc;
    --muted: #9bb2c6;
    --cyan: #42e0d0;
    --blue: #398dff;
}

html, body, [class*="css"] {
    font-family: 'Manrope', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 80% 0%, rgba(23, 104, 126, .22), transparent 32%),
        radial-gradient(ellipse at 0% 55%, rgba(24, 73, 116, .14), transparent 35%),
        var(--bg);
    color: var(--text);
}

.block-container {
    max-width: 1500px;
    padding: 2.5rem 3rem 3rem;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b1c2e 0%, #091625 100%);
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div {
    padding: 2rem 1rem;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: var(--muted);
}

[data-testid="stSidebar"] .stRadio > div {
    gap: 9px;
}

[data-testid="stSidebar"] .stRadio label {
    background: rgba(255,255,255,.025);
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 11px 13px;
    transition: .2s ease;
}

[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(66,224,208,.08);
    border-color: rgba(66,224,208,.2);
}

h1, h2, h3, h4 {
    color: var(--text) !important;
    letter-spacing: -0.045em;
}

h1 {
    font-size: clamp(2rem, 3vw, 2.8rem) !important;
    font-weight: 800 !important;
}

h2, h3 {
    font-weight: 750 !important;
}

p, label, .stCaption {
    color: var(--muted);
}

.eyebrow {
    color: var(--cyan);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.hero {
    position: relative;
    overflow: hidden;
    padding: 42px;
    border-radius: 27px;
    border: 1px solid rgba(66,224,208,.25);
    background:
        radial-gradient(circle at 85% 20%, rgba(66,224,208,.2), transparent 28%),
        linear-gradient(125deg, #122b43 0%, #123d52 55%, #10263e 100%);
    margin-bottom: 28px;
    box-shadow: 0 18px 55px rgba(0,0,0,.18);
}

.hero:after {
    content: "〰";
    position: absolute;
    right: 35px;
    bottom: -60px;
    font-size: 190px;
    line-height: 1;
    color: rgba(66,224,208,.08);
    transform: rotate(-12deg);
}

.hero-label {
    color: var(--cyan);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 3px;
}

.hero h1 {
    margin: 15px 0 10px;
    max-width: 720px;
    font-size: clamp(28px, 3.5vw, 45px) !important;
}

.hero p {
    max-width: 650px;
    color: #c2d7e5;
    font-size: 14px;
    line-height: 1.8;
}

.stat-card {
    position: relative;
    overflow: hidden;
    padding: 23px;
    min-height: 145px;
    border: 1px solid var(--border);
    border-radius: 20px;
    background: linear-gradient(145deg, #172f48, #0e2034);
    margin-bottom: 15px;
    box-shadow: 0 12px 30px rgba(0,0,0,.13);
    transition: transform .2s ease, border-color .2s ease;
}

.stat-card:hover {
    transform: translateY(-3px);
    border-color: rgba(66,224,208,.45);
}

.stat-icon {
    font-size: 21px;
    margin-bottom: 14px;
}

.stat-label {
    color: #9eb7ca;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: .8px;
}

.stat-value {
    color: #f4fbff;
    font-size: clamp(23px, 2vw, 30px);
    font-weight: 800;
    margin-top: 7px;
    letter-spacing: -1px;
}

.stat-note {
    color: var(--cyan);
    font-size: 11px;
    margin-top: 5px;
}

.panel {
    background: linear-gradient(145deg, rgba(19,40,62,.96), rgba(13,29,47,.96));
    border: 1px solid var(--border);
    border-radius: 22px;
    padding: 24px;
    margin-bottom: 20px;
    box-shadow: 0 14px 35px rgba(0,0,0,.12);
}

.panel-title {
    font-size: 19px;
    font-weight: 800;
    color: var(--text);
    margin-bottom: 5px;
}

.panel-subtitle {
    color: #91aabd;
    font-size: 12px;
    margin-bottom: 19px;
}

.feature-card {
    padding: 22px;
    border-radius: 18px;
    border: 1px solid var(--border);
    background: linear-gradient(145deg, #172f48, #11253b);
    min-height: 155px;
    margin-bottom: 13px;
    transition: .2s ease;
}

.feature-card:hover {
    border-color: rgba(66,224,208,.4);
    transform: translateY(-2px);
}

.feature-icon {
    font-size: 27px;
    margin-bottom: 13px;
}

.feature-title {
    color: #f2f9ff;
    font-size: 16px;
    font-weight: 800;
    margin-bottom: 8px;
}

.feature-description {
    color: #a4bacb;
    font-size: 12px;
    line-height: 1.7;
}

div[data-testid="stForm"] {
    background: linear-gradient(145deg, #142b43, #102238);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 25px;
}

.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(105deg, #18a99f, #42e0d0);
    color: #061a24;
    border: 0;
    border-radius: 12px;
    font-weight: 800;
    min-height: 44px;
    transition: .2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: linear-gradient(105deg, #42e0d0, #72f2e4);
    color: #061a24;
    border: 0;
    box-shadow: 0 5px 20px rgba(66,224,208,.2);
}

.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stSelectbox div[data-baseweb="select"],
.stTextArea textarea {
    background: #0b1c2e;
    border-color: #29465f;
    border-radius: 11px;
    color: #f2f8fc;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #172f48, #102238);
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 17px;
}

[data-testid="stMetricLabel"] {
    color: #a9bfd1;
}

[data-testid="stMetricValue"] {
    color: #f4fbff;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 9px;
    background: transparent;
}

.stTabs [data-baseweb="tab"] {
    background: #122840;
    border-radius: 10px 10px 0 0;
    padding: 10px 17px;
}

.stTabs [aria-selected="true"] {
    color: var(--cyan) !important;
    border-bottom: 2px solid var(--cyan) !important;
}

.stRadio > div {
    gap: 7px;
}

.stRadio label {
    border-radius: 10px;
}

hr {
    border-color: var(--border);
}

.calendar-cell {
    min-height: 85px;
    padding: 10px;
    border: 1px solid #29445d;
    border-radius: 13px;
    background: #102238;
    margin: 3px;
    color: #eaf5ff;
    font-size: 13px;
    transition: .2s ease;
}

.calendar-active {
    border-color: rgba(66,224,208,.7);
    background: linear-gradient(145deg, #12404b, #123347);
}

.calendar-distance {
    color: var(--cyan);
    font-size: 11px;
    margin-top: 7px;
}

[data-testid="stAlert"] {
    border-radius: 13px;
}

footer, #MainMenu {
    visibility: hidden;
}

@media (max-width: 800px) {
    .block-container {
        padding: 1.2rem 1rem 2rem;
    }

    .hero {
        padding: 27px 22px;
        border-radius: 20px;
    }

    .panel {
        padding: 17px;
    }

    .stat-card {
        padding: 17px;
        min-height: 125px;
    }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# ВСПОМОГАТЕЛЬНЫЕ КОМПОНЕНТЫ
# =========================================================

def stat_card(icon, label, value, note=""):
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-icon">{icon}</div>
        <div class="stat-label">{label}</div>
        <div class="stat-value">{value}</div>
        <div class="stat-note">{note}</div>
    </div>
    """, unsafe_allow_html=True)


def panel_title(title, subtitle=""):
    st.markdown(f"""
    <div class="panel-title">{title}</div>
    <div class="panel-subtitle">{subtitle}</div>
    """, unsafe_allow_html=True)


def feature_card(icon, title, description):
    st.markdown(f"""
    <div class="feature-card">
        <div class="feature-icon">{icon}</div>
        <div class="feature-title">{title}</div>
        <div class="feature-description">{description}</div>
    </div>
    """, unsafe_allow_html=True)


def chart_style(fig, height=330):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#b6cbdc", family="Manrope"),
        margin=dict(l=10, r=10, t=25, b=10),
        xaxis=dict(
            showgrid=False,
            linecolor="#29445d"
        ),
        yaxis=dict(
            gridcolor="#20384e",
            zerolinecolor="#20384e"
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )
    return fig


# =========================================================
# ЗАПУСК И ПОЛУЧЕНИЕ ДАННЫХ
# =========================================================

init_db()

w = get_workouts()
r = get_results()

total_distance = int(w["distance_m"].sum()) if not w.empty else 0
total_minutes = int(w["duration_min"].sum()) if not w.empty else 0

today = date.today()


# =========================================================
# БОКОВАЯ НАВИГАЦИЯ
# =========================================================

with st.sidebar:
    st.markdown("""
    <div style="padding:5px 0 24px;">
        <div style="font-size:35px;">🏊</div>
        <div style="font-size:23px;font-weight:800;color:#f2f9ff;">
            SwimTracker
        </div>
        <div style="font-size:12px;color:#8da8bd;">
            Твой спортивный центр
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="eyebrow">НАВИГАЦИЯ</div>', unsafe_allow_html=True)

    page = st.radio(
        "Разделы",
        [
            "🏠  Обзор",
            "🏊  Тренировки",
            "📅 План тренировок",
            "📈  Аналитика",
            "🏆  Результаты",
            "🗓️  Календарь",
            "🍎  Питание"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("""
    <div style="
        background:#10263a;
        border:1px solid #23445e;
        border-radius:13px;
        padding:14px;
        font-size:12px;
        color:#9bb4c9;">
        <div style="color:#42dfd0;font-weight:800;margin-bottom:5px;">
            ● Данные сохранены
        </div>
        Твои записи хранятся в локальной базе SQLite.
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# ОБЗОР
# =========================================================

if page == "🏠  Обзор":

    st.markdown(f"""
    <div class="hero">
        <div class="hero-label">SWIM SMARTER · SWIM STRONGER</div>
        <h1>Добро пожаловать в SwimTracker</h1>
        <p>
            Твой центр плавания: тренировки, результаты,
            статистика и заметки о восстановлении.
        </p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c, d = st.columns(4)

    with a:
        stat_card("🏊", "ВСЕГО ТРЕНИРОВОК", len(w), "Записанных занятий")

    with b:
        stat_card(
            "📍", "ОБЩАЯ ДИСТАНЦИЯ",
            f"{total_distance:,} м".replace(",", " "),
            "За всё время"
        )

    with c:
        stat_card(
            "⏱️", "ВРЕМЯ В БАССЕЙНЕ",
            f"{total_minutes // 60} ч {total_minutes % 60} мин",
            "Суммарная продолжительность"
        )

    with d:
        stat_card("🏆", "КОНТРОЛЬНЫЕ ЗАПЛЫВЫ", len(r), "Сохранённых результатов")

    left, right = st.columns([1.6, 1])

    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Твоя активность", "Последние тренировки")

        if w.empty:
            st.info("Здесь появится твоя статистика после первой тренировки.")
        else:
            recent = w.head(8).sort_values("workout_date").copy()
            recent["Дата"] = recent["workout_date"].dt.strftime("%d.%m")

            fig = px.bar(
                recent,
                x="Дата",
                y="distance_m",
                color_discrete_sequence=["#39d9ca"],
                labels={"distance_m": "Дистанция, м"}
            )
            fig.update_traces(marker_line_width=0, marker_cornerradius=7)
            st.plotly_chart(chart_style(fig, 270), use_container_width=True)

            st.markdown("#### Последние записи")

            recent_table = w.head(5).copy()
            recent_table["Дата"] = recent_table["workout_date"].dt.strftime("%d.%m.%Y")

            st.dataframe(
                recent_table[[
                    "Дата", "distance_m", "duration_min", "style"
                ]].rename(columns={
                    "distance_m": "Метры",
                    "duration_min": "Минуты",
                    "style": "Стиль"
                }),
                hide_index=True,
                use_container_width=True
            )

        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Восстановление", "Идеи для повседневного рациона")

        feature_card("🥣", "Завтрак", "Каша, йогурт, фрукты и орехи.")
        feature_card("🍚", "Основной приём пищи", "Рис, паста или картофель, белковый продукт и овощи.")
        feature_card("🍌", "Перекус", "Фрукты, бутерброд или йогурт.")

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Вода сегодня", "Личная отметка")

        amount = get_water(today)
        st.metric("Отмечено стаканов", amount)

        x, y = st.columns(2)

        if x.button("−", key="overview_minus", use_container_width=True):
            set_water(today, amount - 1)
            st.rerun()

        if y.button("＋ Добавить", key="overview_plus", use_container_width=True):
            set_water(today, amount + 1)
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)
        
    # =====================================================
    # ПЛАН ТРЕНИРОВОК
    # =====================================================
    elif page == "📅 План тренировок":

        st.markdown(
            '<div class="eyebrow">ПЛАНИРОВАНИЕ</div>',
            unsafe_allow_html=True
        )
        st.title("План тренировок")
        st.caption("Создавай занятия и следи за своим расписанием.")

        with st.expander("＋ Добавить новую тренировку", expanded=True):
            with st.form("new_training_plan", clear_on_submit=True):
                plan_date = st.date_input(
                    "Дата тренировки",
                    value=pd.Timestamp.today().date()
                )
                plan_title = st.text_input(
                    "Название",
                    placeholder="Например: Техника и выносливость"
                )
                workout_type = st.selectbox(
                    "Тип занятия",
                    ["Техника", "Выносливость", "Скорость",
                     "Восстановление", "Комплекс"]
                )
                duration = st.number_input(
                    "Продолжительность, минут",
                    min_value=1,
                    max_value=300,
                    value=60
                )
                distance = st.number_input(
                    "Планируемая дистанция, метров",
                    min_value=0,
                    max_value=50000,
                    value=2000,
                    step=100
                )
                notes = st.text_area("Заметки")

                submitted = st.form_submit_button(
                    "Сохранить план",
                    use_container_width=True
                )

                if submitted:
                    if plan_title.strip():
                        add_plan(
                            plan_date,
                            plan_title.strip(),
                            workout_type,
                            duration,
                            distance,
                            notes
                        )
                        st.success("Тренировка запланирована!")
                        st.rerun()
                    else:
                        st.warning("Введи название тренировки.")

        st.divider()
        st.subheader("Моё расписание")

        plans = get_plans()

        if plans.empty:
            st.info("Пока планов нет. Добавь свою первую тренировку!")
        else:
            for _, plan in plans.iterrows():
                with st.container(border=True):
                    col1, col2 = st.columns([4, 1])

                    with col1:
                        st.markdown(f"### {plan['title']}")
                        st.write(
                            f"📅 {plan['plan_date'].strftime('%d.%m.%Y')}"
                        )
                        st.write(f"🏊 Тип: {plan['workout_type']}")
                        st.write(
                            f"⏱️ {plan['duration_min']} минут"
                            f" · 📏 {plan['distance_m']} м"
                        )

                        if plan["notes"]:
                            st.caption(f"Заметки: {plan['notes']}")

                        if plan["completed"]:
                            st.success("Тренировка выполнена")
                        else:
                            st.info("Ожидает выполнения")

                    with col2:
                        if not plan["completed"]:
                            if st.button(
                                "Выполнено",
                                key=f"complete_{plan['id']}"
                            ):
                                complete_plan(plan["id"])
                                st.rerun()

                        if st.button(
                            "Удалить",
                            key=f"delete_{plan['id']}"
                        ):
                            delete_plan(plan["id"])
                            st.rerun()



# =========================================================
# ТРЕНИРОВКИ
# =========================================================

elif page == "🏊  Тренировки":

    st.markdown('<div class="eyebrow">ТРЕНИРОВОЧНЫЙ ДНЕВНИК</div>', unsafe_allow_html=True)
    st.title("Тренировки")
    st.caption("Добавляй занятия и просматривай историю плавания.")

    tab_add, tab_history = st.tabs(["＋ Новая тренировка", "История занятий"])

    with tab_add:
        with st.form("workout_form", clear_on_submit=True):
            a, b, c = st.columns(3)

            day = a.date_input("Дата", today)
            distance = b.number_input(
                "Дистанция, метры", 1, 50000, 1000, 50
            )
            duration = c.number_input(
                "Продолжительность, минуты", 1, 600, 30
            )

            a, b, c = st.columns(3)
            style = a.selectbox("Стиль плавания", STYLES)
            pool = b.selectbox("Бассейн", POOLS)
            feeling = c.selectbox("Самочувствие", FEELINGS)

            notes = st.text_area(
                "Заметки",
                placeholder="Например: над чем работал сегодня?"
            )

            submitted = st.form_submit_button(
                "Сохранить тренировку",
                use_container_width=True
            )

            if submitted:
                with connect() as con:
                    con.execute("""
                        INSERT INTO workouts(
                            workout_date, distance_m, duration_min,
                            style, pool, feeling, notes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        day.isoformat(), int(distance), int(duration),
                        style, pool, feeling, notes.strip()
                    ))

                st.success("Тренировка сохранена!")
                st.rerun()

    with tab_history:
        if w.empty:
            st.info("Пока нет тренировок.")
        else:
            styles = ["Все стили"] + sorted(w["style"].dropna().unique().tolist())
            chosen_style = st.selectbox("Фильтр по стилю", styles)

            filtered = w.copy()
            if chosen_style != "Все стили":
                filtered = filtered[filtered["style"] == chosen_style]

            view = filtered.copy()
            view["Дата"] = view["workout_date"].dt.strftime("%d.%m.%Y")

            st.dataframe(
                view[[
                    "id", "Дата", "distance_m", "duration_min",
                    "style", "pool", "feeling", "notes"
                ]].rename(columns={
                    "id": "ID",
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
                    "ID тренировки", min_value=1, step=1,
                    key="delete_workout_id"
                )

                if st.button("Удалить тренировку", key="delete_workout"):
                    with connect() as con:
                        con.execute("DELETE FROM workouts WHERE id=?", (int(rid),))
                    st.success("Запись удалена.")
                    st.rerun()


# =========================================================
# АНАЛИТИКА
# =========================================================

elif page == "📈  Аналитика":

    st.markdown('<div class="eyebrow">ТВОЙ ПРОГРЕСС</div>', unsafe_allow_html=True)
    st.title("Аналитика")
    st.caption("Изучай историю занятий и сравнивай тренировочные показатели.")

    if w.empty:
        st.info("Добавь тренировки, чтобы здесь появились графики.")
    else:
        ordered = w.sort_values("workout_date").copy()
        ordered["Дата"] = ordered["workout_date"].dt.strftime("%d.%m.%Y")

        a, b, c = st.columns(3)

        with a:
            stat_card(
                "📏", "СРЕДНЯЯ ДИСТАНЦИЯ",
                f"{w.distance_m.mean():,.0f} м".replace(",", " "),
                "На одну тренировку"
            )

        with b:
            stat_card(
                "🏊", "САМАЯ ДЛИННАЯ",
                f"{w.distance_m.max():,} м".replace(",", " "),
                "За одно занятие"
            )

        with c:
            stat_card(
                "⏱️", "ОБЩЕЕ ВРЕМЯ",
                f"{total_minutes} мин",
                "Все занятия"
            )

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Дистанция по тренировкам", "Изменение объёма занятий")

        fig = px.line(
            ordered,
            x="Дата",
            y="distance_m",
            markers=True,
            labels={"distance_m": "Дистанция, м"},
            color_discrete_sequence=["#39dfd0"]
        )
        fig.update_traces(line_width=3, marker_size=8)
        st.plotly_chart(chart_style(fig, 360), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Распределение по стилям", "Суммарная дистанция")

        by_style = (
            w.groupby("style", as_index=False)["distance_m"]
            .sum()
            .sort_values("distance_m", ascending=True)
        )

        fig = px.bar(
            by_style,
            x="distance_m",
            y="style",
            orientation="h",
            labels={"distance_m": "Метры", "style": "Стиль"},
            color_discrete_sequence=["#328fff"]
        )
        st.plotly_chart(chart_style(fig, 300), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# РЕЗУЛЬТАТЫ
# =========================================================

elif page == "🏆  Результаты":

    st.markdown('<div class="eyebrow">ЛИЧНЫЕ ДОСТИЖЕНИЯ</div>', unsafe_allow_html=True)
    st.title("Результаты")
    st.caption("Сохраняй контрольные заплывы и отмечай свои лучшие времена.")

    with st.expander("＋ Добавить контрольный результат", expanded=True):
        with st.form("result_form", clear_on_submit=True):
            a, b, c = st.columns(3)

            day = a.date_input("Дата заплыва", today, key="result_day")
            distance = b.selectbox(
                "Дистанция", [50, 100, 200, 400, 800, 1500],
                format_func=lambda x: f"{x} м"
            )
            style = c.selectbox("Стиль", STYLES[:5], key="result_style")

            a, b = st.columns(2)
            minutes = a.number_input("Минуты", 0, 99, 1)
            seconds = b.number_input("Секунды", 0, 59, 30)

            submitted = st.form_submit_button(
                "Сохранить результат", use_container_width=True
            )

            if submitted:
                total_seconds = int(minutes) * 60 + int(seconds)

                if total_seconds <= 0:
                    st.error("Укажи время больше нуля.")
                else:
                    with connect() as con:
                        con.execute("""
                            INSERT INTO results(
                                result_date, distance_m, time_seconds, style
                            ) VALUES (?, ?, ?, ?)
                        """, (
                            day.isoformat(), int(distance),
                            total_seconds, style
                        ))

                    st.success("Результат сохранён!")
                    st.rerun()

    if r.empty:
        st.info("Пока нет контрольных результатов.")
    else:
        st.markdown("### Личные рекорды")

        distances = sorted(r["distance_m"].unique())
        cols = st.columns(min(len(distances), 4))

        for i, dist in enumerate(distances):
            best = r[r["distance_m"] == dist]["time_seconds"].min()
            with cols[i % len(cols)]:
                stat_card(
                    "🏆", f"ЛУЧШЕЕ ВРЕМЯ · {dist} М",
                    format_time(best), "Лучший записанный результат"
                )

        st.markdown("### История результатов")

        view = r.copy()
        view["Дата"] = view["result_date"].dt.strftime("%d.%m.%Y")
        view["Время"] = view["time_seconds"].apply(format_time)

        st.dataframe(
            view[[
                "id", "Дата", "distance_m", "Время", "style"
            ]].rename(columns={
                "id": "ID",
                "distance_m": "Дистанция, м",
                "style": "Стиль"
            }),
            hide_index=True,
            use_container_width=True
        )

        with st.expander("Удалить ошибочный результат"):
            rid = st.number_input(
                "ID результата", min_value=1, step=1,
                key="delete_result_id"
            )

            if st.button("Удалить результат", key="delete_result"):
                with connect() as con:
                    con.execute("DELETE FROM results WHERE id=?", (int(rid),))
                st.success("Результат удалён.")
                st.rerun()


# =========================================================
# КАЛЕНДАРЬ
# =========================================================

elif page == "🗓️  Календарь":

    st.markdown('<div class="eyebrow">ПЛАН И ИСТОРИЯ</div>', unsafe_allow_html=True)
    st.title("Календарь")
    st.caption("Смотри, в какие дни проходили тренировки.")

    chosen = st.date_input(
        "Выбери месяц",
        today.replace(day=1),
        key="calendar_month"
    )

    year, month_number = chosen.year, chosen.month
    month_name = calendar.month_name[month_number]

    first_weekday, days_in_month = calendar.monthrange(year, month_number)
    month_start = date(year, month_number, 1)
    month_end = date(year, month_number, days_in_month)

    if w.empty:
        daily = {}
    else:
        month_data = w[
            (w["workout_date"].dt.date >= month_start) &
            (w["workout_date"].dt.date <= month_end)
        ]

        daily = {}
        for _, row in month_data.iterrows():
            day_number = row["workout_date"].day
            daily.setdefault(day_number, {"count": 0, "distance": 0})
            daily[day_number]["count"] += 1
            daily[day_number]["distance"] += int(row["distance_m"])

    st.markdown(f"### {month_name} {year}")

    weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    cols = st.columns(7)

    for i, weekday in enumerate(weekdays):
        cols[i].markdown(
            f"<div style='text-align:center;color:#51dfd1;font-weight:800;padding:8px;'>{weekday}</div>",
            unsafe_allow_html=True
        )

    cells = [None] * first_weekday + list(range(1, days_in_month + 1))

    while len(cells) % 7:
        cells.append(None)

    for start_index in range(0, len(cells), 7):
        cols = st.columns(7)

        for i, day_number in enumerate(cells[start_index:start_index + 7]):
            with cols[i]:
                if day_number is None:
                    st.markdown(
                        "<div style='height:82px;'></div>",
                        unsafe_allow_html=True
                    )
                else:
                    info = daily.get(day_number)
                    if info:
                        content = (
                            f"<b>{day_number}</b>"
                            f"<div class='calendar-distance'>"
                            f"🏊 {info['count']} зан."
                            f"<br>{info['distance']:,} м"
                            f"</div>"
                        )
                        css_class = "calendar-cell calendar-active"
                    else:
                        content = f"<b>{day_number}</b>"
                        css_class = "calendar-cell"

                    st.markdown(
                        f"<div class='{css_class}'>{content}</div>",
                        unsafe_allow_html=True
                    )

    st.divider()

    month_total = sum(x["distance"] for x in daily.values())
    month_count = sum(x["count"] for x in daily.values())

    a, b = st.columns(2)

    with a:
        stat_card("🏊", "ТРЕНИРОВОК ЗА МЕСЯЦ", month_count, "Занятий")

    with b:
        stat_card(
            "📍", "ДИСТАНЦИЯ ЗА МЕСЯЦ",
            f"{month_total:,} м".replace(",", " "),
            "Суммарная дистанция"
        )


# =========================================================
# ПИТАНИЕ
# =========================================================

elif page == "🍎  Питание":

    st.markdown('<div class="eyebrow">ЗАБОТА О СЕБЕ</div>', unsafe_allow_html=True)
    st.title("Питание и восстановление")
    st.caption("Идеи разнообразного питания и личные отметки воды.")

    meals = [
        ("🥣", "Завтрак", "Каша, йогурт, фрукты и орехи."),
        ("🍌", "Перекус", "Фрукт, бутерброд или йогурт."),
        ("🍚", "Обед", "Рис, гречка или паста, белковый продукт и овощи."),
        ("🥪", "После тренировки", "Обычный полноценный приём пищи или перекус."),
        ("🐟", "Ужин", "Рыба, тофу или бобовые, картофель и овощи."),
        ("💧", "Питьё", "Пей регулярно и ориентируйся на жажду.")
    ]

    cols = st.columns(3)

    for i, (icon, title, description) in enumerate(meals):
        with cols[i % 3]:
            feature_card(icon, title, description)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Дневник воды", "Твои личные отметки")

    day = st.date_input("Дата", today, key="water_day")
    amount = get_water(day)

    st.metric("Отмечено стаканов", amount)

    a, b = st.columns(2)

    if a.button("− Убрать стакан", use_container_width=True):
        set_water(day, amount - 1)
        st.rerun()

    if b.button("＋ Добавить стакан", use_container_width=True):
        set_water(day, amount + 1)
        st.rerun()

    st.caption("Это личный дневник, а не обязательная норма.")
    st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# ПОДВАЛ
# =========================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:18px;color:#7894aa;font-size:12px;">
    🏊 <b style="color:#43d8cc;">SwimTracker</b>
    · Твой спортивный дневник
    <br><br>
    Python · Streamlit · SQLite · Plotly
</div>
""", unsafe_allow_html=True)
