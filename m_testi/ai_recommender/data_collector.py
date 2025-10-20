# m_testi/ai_recommender/data_collector.py
import os
import sys
import django
from pathlib import Path
import pandas as pd

# Django setup
BASE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
import threading

def create_all_students_dataset():
    """Barcha studentlar uchun bitta dataset yaratish - ISHLAYDIAN VERSIYA"""
    
    print("🔍 REAL-TIME: Dataset yangilanmoqda...")
    
    # 1. AVVAL SQL QUERY ORQALI URINISH
    dataset = create_dataset_via_sql()
    
    # 2. AGAR SQL ISHLAMASA, ORM ORQALI
    if dataset is None:
        print("🔄 SQL ishlamadi, ORM orqali urinilmoqda...")
        dataset = create_dataset_via_orm()
    
    # 3. AGAR IKKALASI HAM ISHLAMASA, MAVJUD DATASETNI QAYTARAMIZ
    if dataset is None:
        print("⚠️ Yangi dataset yaratib bo'lmadi, mavjud dataset ishlatiladi")
        try:
            dataset = pd.read_csv('all_students_dataset.csv')
            print(f"✅ Mavjud dataset yuklandi: {len(dataset)} qator")
        except:
            print("❌ Mavjud dataset ham topilmadi")
            return None
    
    return dataset

def create_dataset_via_sql():
    """SQL query orqali dataset yaratish"""
    try:
        print("🔍 SQL query orqali ma'lumot yig'ilmoqda...")
        
        with connection.cursor() as cursor:
            # TEKSHIRISH: Qaysi table lar mavjud?
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print(f"📊 Mavjud table lar: {tables}")
            
            # Sizning table nomlaringizni tekshirish
            query = """
            SELECT 
                a.id_student_id as student_id,
                m.id_mavzu as id_mavzu,
                m.nom as mavzu_nomi,
                m.darajai_dushvori as darajai,
                m.hafta,
                COUNT(a.id_attempt) as testlar,
                SUM(a.oyo_durustmi) as togri_javoblar,
                SUM(a.bali_girifta) as umumiy_ball,
                AVG(a.bali_girifta) as ortacha_ball
            FROM m_testi_attempts a
            JOIN m_testi_testho t ON a.id_test_id = t.id_test
            JOIN m_testi_mavzu m ON t.id_mavzu_id = m.id_mavzu
            GROUP BY a.id_student_id, m.id_mavzu, m.nom, m.darajai_dushvori, m.hafta
            ORDER BY a.id_student_id, m.id_mavzu
            """
            
            cursor.execute(query)
            data = cursor.fetchall()
            
            if not data:
                print("❌ SQL: Hech qanday ma'lumot topilmadi!")
                return None
            
            # DataFrame yaratish
            columns = ['student_id', 'id_mavzu', 'mavzu_nomi', 'darajai', 'hafta', 
                      'testlar', 'togri_javoblar', 'umumiy_ball', 'ortacha_ball']
            df = pd.DataFrame(data, columns=columns)
            
            # Zaiflikni hisoblash
            df['muvaffaqiyat_foizi'] = df['togri_javoblar'] / df['testlar']
            df['tavsiya_berish'] = 0
            df.loc[
                (df['ortacha_ball'] < 1.0) | 
                (df['muvaffaqiyat_foizi'] < 0.6),
                'tavsiya_berish'
            ] = 1
            
            # CSV ga saqlash
            filename = 'all_students_dataset.csv'
            df.to_csv(filename, index=False, encoding='utf-8')
            
            print(f"✅ SQL: Dataset yangilandi - {len(df)} qator, {df['student_id'].nunique()} talaba")
            
            return df
            
    except Exception as e:
        print(f"❌ SQL dataset xatosi: {e}")
        return None

def create_dataset_via_orm():
    """Django ORM orqali dataset yaratish"""
    try:
        print("🔍 Django ORM orqali ma'lumot yig'ilmoqda...")
        
        from m_testi.models import Attempts, Testho, Mavzuho, Students
        
        # Barcha attemptlarni olish
        attempts = Attempts.objects.all().select_related(
            'id_test__id_mavzu', 
            'id_student'
        )
        
        if not attempts:
            print("❌ ORM: Hech qanday attempt topilmadi")
            return None
        
        attempts_data = []
        
        for attempt in attempts:
            mavzu = attempt.id_test.id_mavzu
            
            attempts_data.append({
                'student_id': attempt.id_student.id_student,
                'id_mavzu': mavzu.id_mavzu,
                'mavzu_nomi': mavzu.nom,
                'darajai': mavzu.darajai_dushvori,
                'hafta': mavzu.hafta,
                'oyo_durustmi': attempt.oyo_durustmi,
                'bali_girifta': attempt.bali_girifta
            })
        
        # DataFrame yaratish
        df = pd.DataFrame(attempts_data)
        
        if df.empty:
            print("❌ ORM: DataFrame bo'sh")
            return None
        
        # Gruplab statistikani hisoblash
        grouped = df.groupby(['student_id', 'id_mavzu', 'mavzu_nomi', 'darajai', 'hafta']).agg({
            'oyo_durustmi': ['count', 'sum'],
            'bali_girifta': ['sum', 'mean']
        }).reset_index()
        
        # Column nomlarini to'g'rilash
        grouped.columns = [
            'student_id', 'id_mavzu', 'mavzu_nomi', 'darajai', 'hafta',
            'testlar', 'togri_javoblar', 'umumiy_ball', 'ortacha_ball'
        ]
        
        # Zaiflikni hisoblash
        grouped['muvaffaqiyat_foizi'] = grouped['togri_javoblar'] / grouped['testlar']
        grouped['tavsiya_berish'] = 0
        grouped.loc[
            (grouped['ortacha_ball'] < 1.0) | 
            (grouped['muvaffaqiyat_foizi'] < 0.6),
            'tavsiya_berish'
        ] = 1
        
        # CSV ga saqlash
        filename = 'all_students_dataset.csv'
        grouped.to_csv(filename, index=False, encoding='utf-8')
        
        print(f"✅ ORM: Dataset yaratildi - {len(grouped)} qator, {grouped['student_id'].nunique()} talaba")
        
        return grouped
        
    except Exception as e:
        print(f"❌ ORM dataset xatosi: {e}")
        import traceback
        traceback.print_exc()
        return None

def check_dataset_status():
    """Dataset holatini tekshirish"""
    try:
        if os.path.exists('all_students_dataset.csv'):
            df = pd.read_csv('all_students_dataset.csv')
            print(f"📊 Dataset holati: {len(df)} qator, {df['student_id'].nunique()} talaba")
            print(f"📋 Talabalar: {df['student_id'].unique()}")
            return True
        else:
            print("❌ Dataset fayli mavjud emas")
            return False
    except Exception as e:
        print(f"❌ Dataset tekshirish xatosi: {e}")
        return False

def update_dataset_async():
    """Background da datasetni yangilash"""
    thread = threading.Thread(target=create_all_students_dataset)
    thread.daemon = True
    thread.start()

if __name__ == "__main__":
    # Test qilish
    create_all_students_dataset()
    check_dataset_status()