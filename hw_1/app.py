from datetime import timedelta
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

import pandas as pd
import streamlit as st

DATA_FILE = Path(__file__).parent / "data" / "Online Retail.xlsx"
SOURCE = "https://archive.ics.uci.edu/dataset/352/online%2Bretail"
DOWNLOAD = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
ID_TYPES = {"InvoiceNo": "string", "StockCode": "string"}


@st.cache_data(ttl=3600, max_entries=2)
def load_data():
    if DATA_FILE.exists():
        data = pd.read_excel(DATA_FILE, dtype=ID_TYPES)
    else:
        with urlopen(DOWNLOAD, timeout=30) as response:
            with ZipFile(BytesIO(response.read())) as archive:
                workbook = archive.read(DATA_FILE.name)
        data = pd.read_excel(BytesIO(workbook), dtype=ID_TYPES)
        DATA_FILE.parent.mkdir(exist_ok=True)
        DATA_FILE.write_bytes(workbook)

    data["Description"] = data["Description"].fillna("Без названия")
    data["Amount"] = data["Quantity"] * data["UnitPrice"]
    return data


def filter_rows(data, dates, countries, include_returns):
    start, end = map(pd.Timestamp, dates)
    mask = data["InvoiceDate"].between(start, end + timedelta(days=1), inclusive="left")
    if countries:
        mask &= data["Country"].isin(countries)
    if not include_returns:
        mask &= (
            ~data["InvoiceNo"].str.startswith("C")
            & data["Quantity"].gt(0)
            & data["UnitPrice"].gt(0)
        )
    return data.loc[mask]


@st.cache_data(ttl=900, max_entries=12)
def summarize(dates, countries, include_returns):
    rows = filter_rows(load_data(), dates, countries, include_returns)
    monthly = rows.groupby(pd.Grouper(key="InvoiceDate", freq="MS"))["Amount"].sum()
    by_country = rows.groupby("Country").agg(
        Сумма=("Amount", "sum"),
        Счета=("InvoiceNo", "nunique"),
    ).sort_values("Сумма", ascending=False)
    return monthly, by_country


def reset_filters():
    st.session_state.dates = bounds
    st.session_state.countries = []
    st.session_state.include_returns = False


def remember_search():
    st.session_state.search = st.session_state.search_input


def overview():
    st.title("Обзор продаж")
    monthly, countries = summarize(*filters)
    if countries.empty:
        st.info("По выбранным фильтрам операций нет.")
        return

    st.metric("Сумма операций", f"£{countries['Сумма'].sum():,.2f}")
    st.subheader("Сумма по месяцам, £")
    st.line_chart(monthly.rename("Сумма, £"))
    st.subheader("10 стран с наибольшей суммой, £")
    st.bar_chart(countries["Сумма"].head(10).rename("Сумма, £"), sort=False)
    st.subheader("Число счетов и сумма по странам")
    st.scatter_chart(countries.reset_index(), x="Счета", y="Сумма", color="Country")


def transactions():
    st.title("Операции")
    rows = filter_rows(data, *filters)
    term = st.text_input(
        "Поиск по названию товара или номеру счёта",
        value=st.session_state.get("search", ""),
        key="search_input", on_change=remember_search,
        placeholder="Например, 536365", max_chars=80,
    ).strip()
    if term:
        matches = (
            rows["Description"].str.contains(term, case=False, regex=False)
            | rows["InvoiceNo"].str.contains(term, regex=False)
        )
        rows = rows.loc[matches]
    if rows.empty:
        st.info("Подходящих операций нет.")
        return

    limit = st.selectbox("Строк в таблице", [25, 50, 100], index=1)
    st.caption(f"Найдено строк: {len(rows):,}".replace(",", " "))
    st.dataframe(
        rows.sort_values("InvoiceDate", ascending=False).head(limit),
        hide_index=True,
        column_config={"Amount": st.column_config.NumberColumn("Сумма, £", format="%.2f")},
    )


st.set_page_config(page_title="Online Retail", layout="wide")
try:
    data = load_data()
except (OSError, ValueError, BadZipFile, KeyError) as error:
    st.error(f"Ошибка загрузки данных: {error}")
    st.markdown(f"Скачайте архив с [UCI]({SOURCE}) и положите Excel в `data/Online Retail.xlsx`.")
    st.button("Повторить")
    st.stop()

bounds = (data["InvoiceDate"].min().date(), data["InvoiceDate"].max().date())
page = st.navigation([
    st.Page(overview, title="Обзор продаж"),
    st.Page(transactions, title="Операции"),
])

with st.sidebar:
    st.header("Фильтры")
    dates = st.date_input(
        "Период", bounds, min_value=bounds[0], max_value=bounds[1],
        key="dates", format="DD.MM.YYYY", help="Обе даты входят в период.",
    )
    countries = st.multiselect(
        "Страны", sorted(data["Country"].dropna().unique()),
        key="countries", placeholder="Все страны",
    )
    include_returns = st.toggle("Включать возвраты и корректировки", key="include_returns")
    st.button("Сбросить фильтры", on_click=reset_filters)
    st.markdown(f"[Источник данных]({SOURCE})")

if len(dates) != 2:
    st.info("Выберите обе даты.")
    st.stop()

filters = (dates, countries, include_returns)
page.run()
