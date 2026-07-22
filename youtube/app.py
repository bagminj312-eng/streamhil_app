import streamlit as st
import pandas as pd
import numpy as np
import re
import io
from collections import Counter

import matplotlib.pyplot as plt
import plotly.express as px

from wordcloud import WordCloud

from googleapiclient.discovery import build
import google.generativeai as genai

from konlpy.tag import Okt

from textblob import TextBlob
from langdetect import detect

# ==========================================
# 페이지 설정
# ==========================================

st.set_page_config(
    page_title="YouTube 댓글 AI 분석기",
    page_icon="📺",
    layout="wide"
)

st.title("📺 YouTube 댓글 AI 분석기")
st.caption("댓글 수집 + 감정 분석 + 워드클라우드 + Gemini AI")

# ==========================================
# API KEY
# ==========================================

YOUTUBE_API_KEY = st.secrets["YOUTUBE_API_KEY"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

genai.configure(api_key=GEMINI_API_KEY)

youtube = build(
    "youtube",
    "v3",
    developerKey=YOUTUBE_API_KEY
)

# ==========================================
# 유틸 함수
# ==========================================

def extract_video_id(url):

    patterns = [
        r"v=([^&]+)",
        r"youtu\.be/([^?]+)",
        r"shorts/([^?]+)"
    ]

    for p in patterns:
        match = re.search(p, url)

        if match:
            return match.group(1)

    return None


def get_video_info(video_id):

    req = youtube.videos().list(
        part="snippet,statistics",
        id=video_id
    )

    res = req.execute()

    if len(res["items"]) == 0:
        return None

    item = res["items"][0]

    return {
        "title": item["snippet"]["title"],
        "channel": item["snippet"]["channelTitle"],
        "thumbnail": item["snippet"]["thumbnails"]["high"]["url"],
        "views": item["statistics"].get("viewCount", 0),
        "likes": item["statistics"].get("likeCount", 0),
        "comments": item["statistics"].get("commentCount", 0),
        "date": item["snippet"]["publishedAt"]
    }


def get_comments(video_id, max_comments=1000):

    comments = []

    next_page = None

    progress = st.progress(0)

    while len(comments) < max_comments:

        req = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=100,
            pageToken=next_page,
            textFormat="plainText"
        )

        res = req.execute()

        for item in res["items"]:

            c = item["snippet"]["topLevelComment"]["snippet"]

            comments.append({
                "comment": c["textDisplay"],
                "likes": c["likeCount"],
                "author": c["authorDisplayName"],
                "date": c["publishedAt"]
            })

        progress.progress(
            min(len(comments)/max_comments,1.0)
        )

        next_page = res.get("nextPageToken")

        if not next_page:
            break

    return pd.DataFrame(comments)


# ==========================================
# 감정분석
# ==========================================

def sentiment(text):

    try:
        score = TextBlob(text).sentiment.polarity

        if score > 0.1:
            return "긍정"

        elif score < -0.1:
            return "부정"

        return "중립"

    except:
        return "중립"


# ==========================================
# 언어 감지
# ==========================================

def detect_lang(text):

    try:
        return detect(text)

    except:
        return "unknown"


# ==========================================
# 키워드 추출
# ==========================================

okt = Okt()

stopwords = [
    "영상","진짜","너무","정말","그냥","이거",
    "저거","그리고","입니다","있습니다",
    "ㅋㅋ","ㅎㅎ","진심"
]

def extract_keywords(texts):

    text = " ".join(texts)

    nouns = okt.nouns(text)

    words = []

    for n in nouns:

        if len(n) >= 2 and n not in stopwords:
            words.append(n)

    return Counter(words)


# ==========================================
# 워드클라우드
# ==========================================

def create_wordcloud(counter):

    wc = WordCloud(
        font_path="NanumGothic.ttf",
        width=1000,
        height=500,
        background_color="white"
    )

    img = wc.generate_from_frequencies(counter)

    fig, ax = plt.subplots(figsize=(12,6))

    ax.imshow(img)

    ax.axis("off")

    return fig


# ==========================================
# Gemini 분석
# ==========================================

def ai_analysis(comments):

    model = genai.GenerativeModel("gemini-2.5-flash")

    sample = comments[:300]

    text = "\n".join(sample)

    prompt = f"""
    아래 유튜브 댓글을 분석해줘.

    1. 전체 분위기
    2. 긍정 요소
    3. 부정 요소
    4. 주요 키워드
    5. 대표 의견

    댓글:
    {text}
    """

    response = model.generate_content(prompt)

    return response.text


# ==========================================
# UI
# ==========================================

url = st.text_input(
    "유튜브 링크 입력"
)

max_count = st.slider(
    "댓글 수",
    100,
    1000,
    500
)

# ==========================================
# 분석
# ==========================================

if st.button("분석 시작"):

    video_id = extract_video_id(url)

    if not video_id:

        st.error("링크 오류")

        st.stop()

    with st.spinner("영상 정보 가져오는 중"):

        info = get_video_info(video_id)

    col1, col2 = st.columns([1,3])

    with col1:

        st.image(info["thumbnail"])

    with col2:

        st.subheader(info["title"])

        st.write("채널:", info["channel"])
        st.write("조회수:", format(int(info["views"]),","))
        st.write("좋아요:", format(int(info["likes"]),","))
        st.write("댓글:", format(int(info["comments"]),","))

    st.divider()

    with st.spinner("댓글 수집 중"):

        df = get_comments(
            video_id,
            max_count
        )

    st.success(f"{len(df)}개 댓글 수집 완료")

    # 감정 분석
    df["sentiment"] = df["comment"].apply(sentiment)

    # 언어
    df["lang"] = df["comment"].apply(detect_lang)

    st.subheader("댓글 데이터")

    st.dataframe(df.head())

    # 감정 그래프
    sentiment_count = (
        df["sentiment"]
        .value_counts()
        .reset_index()
    )

    fig = px.pie(
        sentiment_count,
        names="sentiment",
        values="count",
        title="감정 분석"
    )

    st.plotly_chart(fig)

    # 언어 그래프
    lang_count = (
        df["lang"]
        .value_counts()
        .head(10)
        .reset_index()
    )

    fig2 = px.bar(
        lang_count,
        x="lang",
        y="count",
        title="언어 분포"
    )

    st.plotly_chart(fig2)

    # 좋아요 댓글
    st.subheader("TOP 댓글")

    top = (
        df.sort_values(
            "likes",
            ascending=False
        )
        .head(10)
    )

    st.dataframe(
        top[[
            "likes",
            "comment"
        ]]
    )

    # 키워드
    st.subheader("키워드 분석")

    keywords = extract_keywords(
        df["comment"].tolist()
    )

    top_words = pd.DataFrame(
        keywords.most_common(30),
        columns=["word","count"]
    )

    fig3 = px.bar(
        top_words,
        x="word",
        y="count"
    )

    st.plotly_chart(fig3)

    # 워드클라우드
    st.subheader("한글 워드클라우드")

    wc_fig = create_wordcloud(
        keywords
    )

    st.pyplot(wc_fig)

    # AI 분석
    st.subheader("Gemini 분석")

    with st.spinner("AI 분석 중"):

        result = ai_analysis(
            df["comment"].tolist()
        )

    st.write(result)

    # 다운로드
    csv = df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "CSV 다운로드",
        csv,
        "comments.csv",
        "text/csv"
    )
