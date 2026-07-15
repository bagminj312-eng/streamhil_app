import streamlit as st
import requests
import random

# ----------------------------
# OpenWeather API 설정
# ----------------------------
API_KEY = "여기에_본인의_API_KEY"

# ----------------------------
# 음식 데이터
# ----------------------------

foods = {
    "cold": [
        {
            "name": "김치찌개",
            "image": "https://images.unsplash.com/photo-1604908176997-4315f06bde58?w=800",
            "calorie": "450 kcal",
            "nutrition": {
                "탄수화물": "28g",
                "단백질": "24g",
                "지방": "18g"
            },
            "reason": "추운 날씨에는 따뜻한 국물이 최고!"
        },
        {
            "name": "라면",
            "image": "https://images.unsplash.com/photo-1617093727343-374698b1b08d?w=800",
            "calorie": "520 kcal",
            "nutrition": {
                "탄수화물": "72g",
                "단백질": "12g",
                "지방": "18g"
            },
            "reason": "몸을 따뜻하게 해주는 음식입니다."
        }
    ],

    "hot": [
        {
            "name": "냉면",
            "image": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=800",
            "calorie": "430 kcal",
            "nutrition": {
                "탄수화물": "70g",
                "단백질": "15g",
                "지방": "5g"
            },
            "reason": "더운 날에는 시원한 냉면!"
        },
        {
            "name": "팥빙수",
            "image": "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=800",
            "calorie": "390 kcal",
            "nutrition": {
                "탄수화물": "65g",
                "단백질": "8g",
                "지방": "7g"
            },
            "reason": "무더위를 식혀주는 최고의 디저트."
        }
    ],

    "rain": [
        {
            "name": "파전",
            "image": "https://images.unsplash.com/photo-1515003197210-e0cd71810b5f?w=800",
            "calorie": "510 kcal",
            "nutrition": {
                "탄수화물": "42g",
                "단백질": "14g",
                "지방": "30g"
            },
            "reason": "비 오는 날에는 역시 파전!"
        }
    ],

    "normal": [
        {
            "name": "비빔밥",
            "image": "https://images.unsplash.com/photo-1512058564366-18510be2db19?w=800",
            "calorie": "560 kcal",
            "nutrition": {
                "탄수화물": "68g",
                "단백질": "22g",
                "지방": "15g"
            },
            "reason": "균형 잡힌 영양을 제공합니다."
        }
    ]
}


# ----------------------------
# 날씨 조회 함수
# ----------------------------

def get_weather(city):

    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric&lang=kr"

    response = requests.get(url)

    if response.status_code == 200:
        return response.json()

    return None


# ----------------------------
# 추천 음식 선택
# ----------------------------

def recommend_food(temp, weather):

    weather = weather.lower()

    if "rain" in weather:
        return random.choice(foods["rain"])

    elif temp <= 10:
        return random.choice(foods["cold"])

    elif temp >= 28:
        return random.choice(foods["hot"])

    else:
        return random.choice(foods["normal"])


# ----------------------------
# Streamlit UI
# ----------------------------

st.set_page_config(page_title="날씨 음식 추천", page_icon="🍜")

st.title("🍜 오늘 날씨 음식 추천")

city = st.text_input("도시 입력", "Seoul")

if st.button("추천받기"):

    weather = get_weather(city)

    if weather:

        temp = weather["main"]["temp"]
        desc = weather["weather"][0]["description"]
        main_weather = weather["weather"][0]["main"]

        st.subheader("오늘의 날씨")

        st.write(f"🌡 온도 : {temp}°C")
        st.write(f"☁ 상태 : {desc}")

        food = recommend_food(temp, main_weather)

        st.divider()

        st.header(f"🍽 추천 음식 : {food['name']}")

        st.image(food["image"], use_container_width=True)

        st.success(food["reason"])

        st.subheader("칼로리")

        st.write(food["calorie"])

        st.subheader("영양성분")

        st.table(food["nutrition"])

    else:
        st.error("날씨 정보를 가져오지 못했습니다.")
