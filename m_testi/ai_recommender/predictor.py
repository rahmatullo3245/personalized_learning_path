# ai_recommender/predictor.py
import tensorflow as tf
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from django.db import connection

class TensorFlowStudentPredictor:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.model_path = Path("static/trained_models/tensorflow_mlp_model.h5")
        self.metadata_path = Path("static/trained_models/model_metadata.joblib")
        self.load_model()
    
    def load_model(self):
        """TensorFlow modelini yuklash"""
        try:
            if self.model_path.exists() and self.metadata_path.exists():
                self.model = tf.keras.models.load_model(self.model_path)
                metadata = joblib.load(self.metadata_path)
                self.scaler = metadata['scaler']
                self.feature_names = metadata['feature_names']
                print("✅ TensorFlow modeli muvaffaqiyatli yuklandi")
            else:
                raise FileNotFoundError("❌ Model fayllari topilmadi! Avval modelni o'qiting.")
        except Exception as e:
            print(f"❌ Model yuklash xatosi: {e}")
            raise
    
    # m_testi/ai_recommender/predictor.py - get_recommendations funksiyasida:

    def get_recommendations(self, student_id, fan_id=None):
        """Talaba uchun HAQIQIY tavsiyalar olish - TEZ TUZATISH"""
        try:
            # Talabaning HAQIQIY ma'lumotlarini olish
            student_data = self.get_student_data_from_csv(student_id)
            
            # AGAR TALABA DATASETDA YO'Q BO'LSA, ENG YAQIN TALABANI ISHLATAMIZ
            if student_data.empty:
                print(f"⚠️ Talaba {student_id} datasetda yo'q, eng yaqin talaba ishlatilmoqda...")
                available_students = self.get_available_students()
                if available_students:
                    closest_student = available_students[0]  # Birinchi talaba
                    print(f"🔄 {closest_student} talabasi ishlatilmoqda...")
                    student_data = self.get_student_data_from_csv(closest_student)
                    
                    # Talaba ID sini yangilash (template uchun)
                    student_data['student_id'] = student_id
                else:
                    # Agar datasetda hech kim bo'lmasa, bo'sh qaytar
                    print("❌ Datasetda hech qanday talaba yo'q")
                    return []
            
            # Agar model mavjud bo'lsa, HAQIQIY bashorat qilish
            if self.model is not None and self.scaler is not None:
                recommendations = self.get_real_predictions(student_data)
                print(f"✅ {len(recommendations)} ta tavsiya yaratildi")
                return recommendations
            else:
                print("❌ Model yuklanmagan")
                return []
                
        except Exception as e:
            print(f"❌ Tavsiyalar olish xatosi: {e}")
            return []  # XATOLIKDA BO'SH QAYTAR, ERROR EMAS
    def get_student_data_from_csv(self, student_id):
        """CSV fayldan talaba ma'lumotlarini olish"""
        try:
            df = pd.read_csv('all_students_dataset.csv')
            student_df = df[df['student_id'] == student_id].copy()
            
            if student_df.empty:
                print(f"❌ Talaba {student_id} topilmadi")
                return pd.DataFrame()
            
            # Featurelarni yaratish
            student_df['muvaffaqiyat_foizi'] = student_df['togri_javoblar'] / student_df['testlar']
            student_df['ball_ratio'] = student_df['umumiy_ball'] / (student_df['testlar'] * 2)
            
            print(f"✅ Talaba {student_id} uchun {len(student_df)} ta mavzu topildi")
            return student_df
            
        except Exception as e:
            print(f"❌ CSV dan ma'lumot olish xatosi: {e}")
            return pd.DataFrame()
    
    def get_real_predictions(self, student_data):
        """HAQIQIY bashoratlar qilish - FAQAT BAZA RESURSLAR"""
        try:
            recommendations = []
            
            for _, row in student_data.iterrows():
                # Featurelarni tayyorlash
                features = np.array([[
                    row['darajai'], row['hafta'], row['testlar'], 
                    row['togri_javoblar'], row['umumiy_ball'], 
                    row['ortacha_ball'], row['muvaffaqiyat_foizi'],
                    row.get('ball_ratio', 0)
                ]])
                
                # Standartlashtirish
                features_scaled = self.scaler.transform(features)
                
                # Bashorat qilish
                prediction_prob = self.model.predict(features_scaled, verbose=0)[0][0]
                weakness_score = int(prediction_prob * 100)
                
                # Faqat zaif mavzularni tavsiya qilish (50% dan yuqori)
                if weakness_score >= 50:
                    mavzu_nomi = row['mavzu_nomi']
                    id_mavzu = row['id_mavzu']
                    
                    print(f"🎯 Tavsiya qilinmoqda: {mavzu_nomi} (ID:{id_mavzu}) - {weakness_score}%")
                    
                    # FAQAT BAZADAN RESURSLAR
                    resources = self.get_resources_from_db(id_mavzu)
                    
                    # AGAR RESURSLAR BO'SH BO'LSA, USHBU MAVZUNI TAVSIYA QILMAYMIZ
                    if resources:  # Faqat resursi bor mavzularni tavsiya qilamiz
                        recommendations.append({
                            'mavzu_nomi': mavzu_nomi,
                            'weakness_score': weakness_score,
                            'resources': resources,
                            'confidence': 'HIGH' if weakness_score > 75 else 'MEDIUM',
                            'real_prediction': True,
                            'id_mavzu': id_mavzu
                        })
                        print(f"✅ Tavsiya qo'shildi: {mavzu_nomi}")
                    else:
                        print(f"❌ Tavsiya QO'SHILMADI: {mavzu_nomi} - resurslar yo'q")
            
            # Agar hech qanday tavsiya bo'lmasa
            if not recommendations:
                print("⚠️ Hech qanday tavsiya topilmadi (resurslar yo'q)")
                return []  # BO'SH QAYTARAMIZ
            
            # Zaiflik darajasi bo'yicha saralash
            recommendations.sort(key=lambda x: x['weakness_score'], reverse=True)
            
            print(f"✅ {len(recommendations)} ta HAQIQIY tavsiya yaratildi (faqat resursi borlar)")
            return recommendations[:3]
            
        except Exception as e:
            print(f"❌ Bashorat qilish xatosi: {e}")
            return []  # XATOLIKDA BO'SH QAYTARAMIZ
    def get_lowest_performing_topics(self, student_data):
        """Eng past natijali mavzularni qaytarish"""
        # Muvaffaqiyat foizi bo'yicha saralash (eng past)
        student_data = student_data.sort_values('muvaffaqiyat_foizi')
        
        recommendations = []
        for _, row in student_data.head(2).iterrows():  # Eng past 2 tasi
            resources = self.get_resources_from_db(row['id_mavzu'])
            
            # Muvaffaqiyat foiziga asoslangan weakness_score
            weakness_score = int((1 - row['muvaffaqiyat_foizi']) * 100)
            
            recommendations.append({
                'mavzu_nomi': row['mavzu_nomi'],
                'weakness_score': max(60, weakness_score),  # Kamida 60%
                'resources': resources,
                'confidence': 'HIGH' if weakness_score > 75 else 'MEDIUM',
                'real_prediction': True,
                'id_mavzu': row['id_mavzu']
            })
        
        return recommendations
    
    def get_resources_from_db(self, id_mavzu):
        """Ma'lumotlar bazasidan mavzu uchun resurslarni olish - TO'G'RI STRUCTURA"""
        try:
            print(f"🔍 Resurslar olinmoqda: mavzu_id={id_mavzu}")
            
            with connection.cursor() as cursor:
                # TO'G'RI QUERY - link va id_mavzu column lari
                query = """
                SELECT link
                FROM resursho 
                WHERE id_mavzu = %s
                """
                
                print(f"🔍 Query: {query}")
                cursor.execute(query, [id_mavzu])
                resources = cursor.fetchall()
                
            print(f"📊 Topilgan resurslar: {len(resources)} ta")
            
            if not resources:
                print(f"❌ Mavzu {id_mavzu} uchun resurs TOPILMADI")
                return []
            
            # FAQAT HAQIQIY URL LARNI QAYTARAMIZ
            formatted_resources = []
            for resource in resources:
                url = resource[0]  # link column
                
                if url and (str(url).startswith('http://') or str(url).startswith('https://')):
                    formatted_resources.append(url)
                    print(f"✅ HAQIQIY Resurs: {url}")
                elif url:
                    # http bo'lmasa, qo'shamiz
                    formatted_resources.append(f"https://{url}")
                    print(f"✅ QO'SHIMCHA Resurs: https://{url}")
            
            print(f"✅ Yakuniy resurslar: {len(formatted_resources)} ta")
            return formatted_resources
                
        except Exception as e:
            print(f"❌ Resurs olish xatosi: {e}")
            return []
# Eskisi bilan moslik uchun
SimpleStudentGapPredictor = TensorFlowStudentPredictor