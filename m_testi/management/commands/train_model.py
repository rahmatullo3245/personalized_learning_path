# m_testi/management/commands/train_model.py
import os
import sys
import django
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout
from tensorflow.keras.optimizers import Adam
import joblib
import json
from datetime import datetime

# Django setup
BASE_DIR = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'TEZ TensorFlow Model - REAL-TIME uchun'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dataset',
            type=str,
            default='all_students_dataset.csv',
            help='Dataset fayli nomi'
        )
        parser.add_argument(
            '--epochs',
            type=int, 
            default=15,  # TEZROQ - real-time uchun
            help='Training epochs'
        )
        parser.add_argument(
            '--batch_size',
            type=int,
            default=16,  # TEZROQ - real-time uchun
            help='Batch size'
        )
    
    def handle(self, *args, **options):
        self.stdout.write("🚀 TEZ TensorFlow Model - REAL-TIME trengi...")
        
        try:
            # 1. HAQIQIY MA'LUMOTLARNI YUKLASH
            dataset_path = options['dataset']
            self.stdout.write(f"📊 Ma'lumotlar yuklanmoqda: {dataset_path}")
            
            if not os.path.exists(dataset_path):
                self.stdout.write(self.style.ERROR(f"❌ Dataset fayli topilmadi: {dataset_path}"))
                return
            
            df = pd.read_csv(dataset_path)
            
            if len(df) < 5:
                self.stdout.write(self.style.WARNING("❌ Ma'lumotlar yetarli emas!"))
                return
                
            self.stdout.write(f"✅ Ma'lumotlar yuklandi: {df.shape[0]} qator, {df.shape[1]} ustun")
            self.stdout.write(f"📊 Talabalar soni: {df['student_id'].nunique()}")
            
            # 2. TEZ MA'LUMOTLARNI TAYYORLASH
            X, y, feature_names, scaler = self.prepare_real_data_fast(df)
            
            # 3. TEZ MODEL YARATISH VA O'QITISH
            model = self.build_and_train_fast_model(
                X, y, 
                epochs=options['epochs'],
                batch_size=options['batch_size']
            )
            
            # 4. TEZ BAHOLASH
            accuracy = self.evaluate_fast_model(model, X, y)
            
            # 5. TEZ SAQLASH
            self.save_fast_model(model, scaler, feature_names, accuracy, len(X))
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ TEZ Model tayyor! Aniqlik: {accuracy:.2%} | {len(X)} namuna | {df['student_id'].nunique()} talaba"
                )
            )
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Xatolik: {str(e)}"))
            import traceback
            traceback.print_exc()
    
    def prepare_real_data_fast(self, df):
        """TEZ ma'lumotlar tayyorlash - real-time uchun"""
        self.stdout.write("🔧 TEZ ma'lumotlar tayyorlanmoqda...")
        
        # Feature engineering
        df['muvaffaqiyat_foizi'] = df['togri_javoblar'] / df['testlar']
        df['ball_ratio'] = df['umumiy_ball'] / (df['testlar'] * 2)
        
        # Faqat kerakli featurelar
        feature_columns = [
            'darajai', 'hafta', 'testlar', 'togri_javoblar', 
            'umumiy_ball', 'ortacha_ball', 'muvaffaqiyat_foizi', 'ball_ratio'
        ]
        
        X = df[feature_columns].fillna(0)
        y = df['tavsiya_berish']
        
        # Tez scaler
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        self.stdout.write(f"✅ {X.shape[1]} ta feature, {len(X)} ta namuna tayyorlandi")
        self.stdout.write(f"📈 Target taqsimoti: {y.value_counts().to_dict()}")
        
        return X_scaled, y, feature_columns, scaler
    
    def build_and_train_fast_model(self, X, y, epochs=15, batch_size=16):
        """TEZ TensorFlow modelini yaratish va o'qitish"""
        self.stdout.write("🤖 TEZ TensorFlow Modeli qurilmoqda...")
        
        # Train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # SODDA Model architektura - tezroq trening uchun
        model = Sequential([
            Dense(64, activation='relu', input_shape=(X_train.shape[1],)),
            Dropout(0.2),
            Dense(32, activation='relu'),
            Dropout(0.1),
            Dense(1, activation='sigmoid')  # Binary classification
        ])
        
        # Tez kompilyatsiya
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy']
        )
        
        self.stdout.write("🎯 TEZ Model o'qitilmoqda...")
        
        # QISQA trening - verbose=0 (loglamaslik)
        history = model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_data=(X_test, y_test),
            verbose=0,  # Loglamaslik - tezroq
            callbacks=[
                tf.keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True)
            ]
        )
        
        self.stdout.write(f"📈 Trening tugadi: {len(history.history['accuracy'])} epoch")
        
        return model
    
    def evaluate_fast_model(self, model, X, y):
        """TEZ baholash"""
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Tez baholash
        test_loss, test_accuracy = model.evaluate(X_test, y_test, verbose=0)
        
        # Qisqa classification report
        y_pred = (model.predict(X_test, verbose=0) > 0.5).astype("int32")
        
        self.stdout.write(f"📊 TEZ baholash: {test_accuracy:.2%}")
        
        return test_accuracy
    
    def save_fast_model(self, model, scaler, feature_names, accuracy, n_samples):
        """TEZ saqlash - real-time uchun"""
        self.stdout.write("💾 TEZ Model saqlanmoqda...")
        
        # Papka yaratish
        model_dir = Path("static/trained_models")
        model_dir.mkdir(parents=True, exist_ok=True)
        
        # 1. TensorFlow modelini saqlash (.h5)
        model_path = model_dir / "tensorflow_mlp_model.h5"
        model.save(model_path)
        
        # 2. Scaler va metadata ni saqlash (.joblib)
        metadata = {
            'feature_names': feature_names,
            'accuracy': accuracy,
            'n_samples': n_samples,
            'created_date': datetime.now().isoformat(),
            'model_type': 'tensorflow_mlp_fast',
            'input_shape': model.input_shape[1:],
            'scaler': scaler
        }
        
        joblib_path = model_dir / "model_metadata.joblib"
        joblib.dump(metadata, joblib_path)
        
        # 3. Qisqa history
        history_path = model_dir / "training_history.json"
        with open(history_path, 'w') as f:
            json.dump({
                'accuracy': accuracy,
                'n_samples': n_samples,
                'timestamp': datetime.now().isoformat()
            }, f, indent=2)
        
        self.stdout.write(self.style.SUCCESS("✅ TEZ Model saqlandi:"))
        self.stdout.write(f"   📄 {model_path}")
        self.stdout.write(f"   📄 {joblib_path}")

if __name__ == "__main__":
    command = Command()
    command.handle()