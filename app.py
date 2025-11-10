import streamlit as st
from PIL import Image, ImageOps
import numpy as np
from keras.models import load_model
import cv2
import firebase_admin
from firebase_admin import credentials, db
import os
import validators
from dotenv import load_dotenv
import altair as alt
import pandas as pd
import smtplib
from email.mime.text import MIMEText

# Load environment variables
load_dotenv()
FIREBASE_DB_URL = os.getenv('FIREBASE_DB_URL')
GMAIL_USERNAME = os.getenv('GMAIL_USERNAME')
GMAIL_PASSWORD = os.getenv('GMAIL_PASSWORD')
RECEIVER = ["arjunkamalasanan36@gmail.com"]

# Email alert bodies
body_flood = "Flood detected"
body_water = "Soil is dry!! Please Irrigate"
LeafBlast = "Crop is highly vulnerable to Leaf Blast as Temperature is between 23.88°C and 25.51°C"
LeafBlight = "Crop is highly vulnerable to Leaf Blight as Temperature is between 25.21°C and 32.09°C"
BrownSpot = "Crop is highly vulnerable to Brown Spot as Temperature is between 23.79°C and 32.83°C"

# Validate Firebase URL
if not FIREBASE_DB_URL or not validators.url(FIREBASE_DB_URL):
    st.error("FIREBASE_DB_URL is missing or invalid. Please set a valid URL in your .env file.")
    st.stop()

# Initialize Firebase
def initialize_firebase():
    if not firebase_admin._apps:
        cred = credentials.Certificate('credentials.json')
        firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_DB_URL})
    return firebase_admin

# Email sending function
def send_email(body):
    try:
        msg = MIMEText(body)
        msg['From'] = GMAIL_USERNAME
        msg['To'] = ', '.join(RECEIVER)
        msg['Subject'] = "Agricapture Alert"
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(GMAIL_USERNAME, GMAIL_PASSWORD)
        server.sendmail(GMAIL_USERNAME, RECEIVER, msg.as_string())
        server.quit()
        print('Email sent successfully! 🚀')
    except Exception as e:
        print(f"Email error: {e}")

# App configuration
st.set_page_config(page_title="AgriCapture", page_icon="agricaptureLogo.png", layout="wide")
st.sidebar.image("agricaptureLogo.png", use_column_width=True)

# Load model and labels
model = load_model("./model/rice_leaf_diseases.h5", compile=False)
class_names = [line.strip() for line in open("./model/diseases_labels.txt", "r")]
np.set_printoptions(suppress=True)

# Firebase and DB reference
firebase_admin = initialize_firebase()
db_ref = firebase_admin.db.reference('/')

# Load solution CSV
df = pd.read_csv("solutions.csv")

def get_categories():
    return df['Category'].unique()

def get_solutions(category):
    return df[df['Category'] == category][['Solution', 'Description', 'Dosage', 'Product Link']]

def preprocess_image(image):
    size = (224, 224)
    return ImageOps.fit(image, size, Image.Resampling.LANCZOS)

def is_leaf(image):
    img_array = np.array(image)
    hsv_image = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV)
    lower_green = np.array([35, 50, 50])
    upper_green = np.array([90, 255, 255])
    mask = cv2.inRange(hsv_image, lower_green, upper_green)
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        if max([cv2.contourArea(c) for c in contours]) > 1000:
            return True
    return False

def predict_image(image):
    image = preprocess_image(image)
    if not is_leaf(image):
        st.error("Uploaded image does not contain a leaf.")
        return None, None
    image_array = np.asarray(image)
    normalized_image_array = (image_array.astype(np.float32) / 127.5) - 1
    data = np.ndarray(shape=(1, 224, 224, 3), dtype=np.float32)
    data[0] = normalized_image_array
    prediction = model.predict(data)
    index = np.argmax(prediction)
    return class_names[index], prediction[0][index]

def make_donut(input_response, input_text, input_color):
    colors = {
        'blue': ['#29b5e8', '#155F7A'],
        'green': ['#27AE60', '#12783D'],
        'orange': ['#F39C12', '#875A12'],
        'red': ['#E74C3C', '#781F16']
    }
    chart_color = colors.get(input_color, ['#999999', '#333333'])
    source = pd.DataFrame({"Topic": ['', input_text], "% value": [100 - input_response, input_response]})
    source_bg = pd.DataFrame({"Topic": ['', input_text], "% value": [100, 0]})
    plot = alt.Chart(source).mark_arc(innerRadius=45, cornerRadius=25).encode(
        theta="% value",
        color=alt.Color("Topic:N", scale=alt.Scale(domain=[input_text, ''], range=chart_color), legend=None)
    ).properties(width=160, height=160)
    text = plot.mark_text(align='center', color="#29b5e8", fontSize=22, fontWeight=700).encode(
        text=alt.value(f'{input_response}'))
    plot_bg = alt.Chart(source_bg).mark_arc(innerRadius=45, cornerRadius=20).encode(
        theta="% value",
        color=alt.Color("Topic:N", scale=alt.Scale(domain=[input_text, ''], range=chart_color), legend=None)
    ).properties(width=160, height=160)
    return plot_bg + plot + text

def display_realtime_data():
    data = db_ref.get()
    if data:
        st.write("Real-time Data:")
        keys = list(data.keys())
        cols = st.columns(3)
        for i, key in enumerate(keys):
            if key == 'SoilMoisture':
                if data[key] == 100:
                    send_email(body_flood)
                elif data[key] <= 3:
                    send_email(body_water)
            if key == 'Temperature':
                temp = data[key]
                if 23.88 <= temp <= 25.51:
                    send_email(LeafBlast)
                elif 25.21 <= temp <= 32.09:
                    send_email(LeafBlight)
                elif 23.79 <= temp <= 32.83:
                    send_email(BrownSpot)
            with cols[i % 3]:
                st.text(key)
                st.altair_chart(make_donut(data[key], key, 'blue'), use_container_width=True)
    else:
        st.write("No real-time data available.")

def home():
    st.title("AGRICAPTURE")
    st.write("This app helps in predicting rice leaf diseases and monitoring real-time environmental data.")
    display_realtime_data()
    st.image('./SensorTable.jpg', caption="Disease correlations with sensor data")

def prediction():
    st.title("Disease Prediction")
    option = st.selectbox("Choose an option", ["Upload Image", "Take a picture"])
    if option == "Upload Image":
        uploaded_file = st.file_uploader("Upload a leaf image", type=["jpg", "jpeg", "png"])
        if uploaded_file:
            img = Image.open(uploaded_file)
            st.image(img, caption="Uploaded Image", use_column_width=True)
            if st.button("Proceed"):
                class_name, confidence_score = predict_image(img)
                if class_name:
                    category = class_name[2:]
                    st.write(f"Prediction: {category}")
                    st.write(f"Confidence: {confidence_score:.2f}")
                    if category in get_categories():
                        st.write("Suggested Solutions:")
                        st.table(get_solutions(category))
                    else:
                        st.warning("No solution found for this disease.")
    elif option == "Take a picture":
        img_file = st.camera_input("Take a picture")
        if img_file:
            img = Image.open(img_file)
            st.image(img, caption="Captured Image", use_column_width=True)
            if st.button("Proceed"):
                class_name, confidence_score = predict_image(img)
                if class_name:
                    category = class_name[2:]
                    st.write(f"Prediction: {category}")
                    st.write(f"Confidence: {confidence_score:.2f}")
                    if category in get_categories():
                        st.write("Suggested Solutions:")
                        st.table(get_solutions(category))
                    else:
                        st.warning("No solution found for this disease.")

def main():
    menu = ["Home", "Prediction"]
    choice = st.sidebar.selectbox("Menu", menu)
    if choice == "Home":
        home()
    elif choice == "Prediction":
        prediction()

if __name__ == "__main__":
    main()
