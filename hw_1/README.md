# Online Retail

Простой дашборд продаж на Streamlit. В обзоре можно сравнить страны и посмотреть динамику по месяцам. В таблице — найти товар или счёт.

Данные — [Online Retail с UCI](https://archive.ics.uci.edu/dataset/352/online%2Bretail), 541 909 строк и 8 столбцов, лицензия CC BY 4.0. Excel скачивается при первом запуске. Если загрузка не сработала, распакуйте архив с UCI и положите файл в `data/Online Retail.xlsx`.

## Запуск

Откройте папку проекта в PyCharm, выберите Python 3.11–3.13 и выполните в терминале проекта:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
