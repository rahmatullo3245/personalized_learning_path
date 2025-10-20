from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import connection
from .models import Students, Testho, Examho, Attempts
import json
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
from django.db.models import Sum, Count, Avg
from itertools import chain
from django.db.models.functions import Random
#from .ai_recommender import SimpleStudentGapPredictor
TEST_TYPES = ("одӣ", "бисёрҷавоба", "муофиқоварӣ")

def _desired_split(n:int):
    a = round(n * 0.40)
    b = round(n * 0.30)
    c = n - a - b
    return {"одӣ": a, "бисёрҷавоба": b, "муофиқоварӣ": c}

def get_balanced_random_test_ids(exam, student):
    base_qs = Testho.objects.filter(id_mavzu__id_fan=exam.id_fan)
    attempted_ids = Attempts.objects.filter(
        id_student=student, id_test__in=base_qs
    ).values_list('id_test', flat=True)

    N = int(exam.adadi_test)
    desired = _desired_split(N)

    pools = {
        t: base_qs.filter(namudi_test=t)
                  .exclude(id_test__in=attempted_ids)
                  .order_by(Random())
        for t in TEST_TYPES
    }

    avail = {t: pools[t].count() for t in TEST_TYPES}
    take = {t: min(desired[t], avail[t]) for t in TEST_TYPES}

    # Пур кардани норасоӣ аз дигар намудҳо
    deficit = N - sum(take.values())
    if deficit > 0:
        caps = {t: max(0, avail[t] - take[t]) for t in TEST_TYPES}
        order = ["одӣ", "бисёрҷавоба", "муофиқоварӣ"]
        i = 0
        while deficit > 0 and sum(caps.values()) > 0:
            t = order[i % 3]
            if caps[t] > 0:
                take[t] += 1
                caps[t] -= 1
                deficit -= 1
            i += 1

    selected_ids = list(chain.from_iterable(
        pools[t].values_list('id_test', flat=True)[:take[t]] for t in TEST_TYPES
    ))

    # Агар ҳанӯз ба N нарасид — пур кардан аз боқимонда
    if len(selected_ids) < N:
        extra_qs = base_qs.exclude(id_test__in=attempted_ids)\
                          .exclude(id_test__in=selected_ids)\
                          .order_by(Random())
        selected_ids += list(extra_qs.values_list('id_test', flat=True)[:(N - len(selected_ids))])

    return selected_ids


def home_view(request):
    # Agar student allaqachon login qilgan bo'lsa, test sahifasiga yo'naltiramiz
    if 'student_id' in request.session:
        try:
            student = Students.objects.get(id_student=request.session['student_id'])
            # Faol imtihonni topish
            exams = Examho.objects.filter(id_guruh=student.id_guruh)
            now = timezone.localtime(timezone.now()) + timedelta(hours=5)
            active_exam = None
            
            for exam in exams:
                exam_start = timezone.localtime(exam.sana)
                exam_end = exam_start + timedelta(minutes=exam.vaqt_daqiqa)
                if exam_start <= now <= exam_end:
                    active_exam = exam
                    break
            
            if active_exam:
                return redirect('student_test', student_id=student.id_student, exam_id=active_exam.id_exam)
        except:
            # Agar muammo bo'lsa, sessionni tozalab home ga qaytaramiz
            if 'student_id' in request.session:
                del request.session['student_id']
    
    return render(request, 'home.html')


def login_view(request):
    if request.method == "POST":
        student_input = request.POST.get("student_id", "").strip()
        password = request.POST.get("password", "").strip()
        
        # st prefiksini olib tashlash
        if student_input.startswith("st"):
            student_number = student_input[2:]
        else:
            student_number = student_input

        # Students jadvalidan tekshirish
        try:
            student = Students.objects.get(id_student=int(student_number))
            
            # Parolni tekshirish
            if student.password != password:
                messages.error(request, "Парол нодуруст аст!")
                return render(request, "login.html")
            
            # Talabaning guruhi uchun imtihonlar mavjudligini tekshirish
            exams = Examho.objects.filter(id_guruh=student.id_guruh)
            if not exams.exists():
                messages.error(request, "Барои гурӯҳи шумо имтиҳон мавҷуд нест!")
                return render(request, "login.html")
            
            # Hozirgi vaqtda faol imtihonni topish
            now = timezone.localtime(timezone.now()) + timedelta(hours=5)
            active_exam = None
            
            for exam in exams:
                exam_start = timezone.localtime(exam.sana)
                exam_end = exam_start + timedelta(minutes=exam.vaqt_daqiqa)
                
                # Faqat boshlangan va tugamagan imtihonlarni qabul qilamiz
                if exam_start <= now <= exam_end:
                    active_exam = exam
                    break
            
            if not active_exam:
                # Qaysi imtihonlar borligini ko'rsatish
                upcoming_exams = [exam for exam in exams if timezone.localtime(exam.sana) > now]
                if upcoming_exams:
                    next_exam = upcoming_exams[0]
                    time_until = timezone.localtime(next_exam.sana) - now
                    minutes_until = int(time_until.total_seconds() / 60)
                    messages.error(request, f"Имтиҳон ҳанӯз оғоз нашудaаст! имтиҳони ояндаи шумо баъди {minutes_until} дақиқа сар мешавад.")
                else:
                    messages.error(request, "Ҳозирзамон барои шумо имтиҳон мавҷуд нест!")
                return render(request, "login.html")
            
            # Test sonini tekshirish (3 dan katta bo'lishi kerak)
            tests_count = Testho.objects.filter(id_mavzu__id_fan=active_exam.id_fan).count()
            if tests_count < 5:
                messages.error(request, "Тестҳо ҳанӯз пурра тайёр нашудаанд!")
                return render(request, "login.html")
            
            # Sessionga student ma'lumotlarini saqlash
            request.session['student_id'] = student.id_student
            request.session['student_name'] = student.fullname
            request.session.modified = True
            
            # Topildi → student_test sahifasiga yo'naltirish
            return redirect('student_test', student_id=student.id_student, exam_id=active_exam.id_exam)
            
        except Students.DoesNotExist:
            messages.error(request, "Бо ин логин донишҷӯ мавҷуд нест!")
            return render(request, "login.html")
        except ValueError:
            messages.error(request, "Логини нодуруст ворид кардед!")
            return render(request, "login.html")
    
    return render(request, "login.html")

def student_login_required(view_func):
    def wrapper(request, *args, **kwargs):
        if 'student_id' not in request.session:
            messages.error(request, "Илтимос, аввал ба система ворид шавед!")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


def logout_view(request):
    # Sessionni tozalash
    if 'student_id' in request.session:
        del request.session['student_id']
    if 'student_name' in request.session:
        del request.session['student_name']
    
    #messages.success(request, "Шумо бомуваффақият аз система хориҷ шудед!")
    return redirect('home')


# YANGI: To'g'ri ishlaydigan ball hisoblash funksiyasi
# YANGI: Bazadagi durust maydonini tekshiruvchi funksiya
def calculate_score(test, post_data):
    """
    Test turi bo'yicha ball hisoblash
    """
    print(f"DEBUG calculate_score: Test turi: {test.namudi_test}")
    print(f"DEBUG calculate_score: Test ID: {test.id_test}")
    print(f"DEBUG calculate_score: Durust maydoni: '{test.durust}'")
    print(f"DEBUG calculate_score: POST ma'lumotlari: {dict(post_data)}")
    
    if test.namudi_test == "одӣ":
        # Oddiy test - to'g'ri bo'lsa 2 ball, noto'g'ri bo'lsa 0 ball
        user_answer = post_data.get('answer', '').strip().lower()
        correct_answer_key = (test.durust or "").strip().lower()
        
        print(f"DEBUG одӣ: Foydalanuvchi javobi (key): '{user_answer}'")
        print(f"DEBUG одӣ: To'g'ri javob (key): '{correct_answer_key}'")
        
        # Variantlarni solishtirish
        variant_mapping = {
            'a': test.varianti_a.lower(),
            'b': test.varianti_b.lower(), 
            'c': test.varianti_c.lower(),
            'd': test.varianti_d.lower()
        }
        
        user_variant_text = variant_mapping.get(user_answer, '')
        correct_variant_text = variant_mapping.get(correct_answer_key, '')
        
        print(f"DEBUG одӣ: Foydalanuvchi variant matni: '{user_variant_text}'")
        print(f"DEBUG одӣ: To'g'ri variant matni: '{correct_variant_text}'")
        
        # To'g'ri javobni tekshirish
        is_correct = user_variant_text == correct_variant_text
        score = 2 if is_correct else 0
        
        if is_correct:
            print("DEBUG одӣ: ✅ TO'G'RI JAVOB! 2 ball")
        else:
            print("DEBUG одӣ: ❌ NOTO'G'RI JAVOB! 0 ball")
            
        return score, is_correct

    elif test.namudi_test == "бисёрҷавоба":
        # Ko'p javobli test
        correct_answers_keys = [ans.strip().lower() for ans in (test.durust or "").split(',') if ans.strip()]
        print(f"DEBUG бисёрҷавоба: To'g'ri javob kalitlari: {correct_answers_keys}")
        
        # Foydalanuvchi tanlovlarini olish
        user_selected_keys = []
        for option in ['a', 'b', 'c', 'd']:
            if post_data.get(f'answer_{option}'):
                user_selected_keys.append(option.lower())
        
        print(f"DEBUG бисёрҷавоба: Foydalanuvchi tanlov kalitlari: {user_selected_keys}")
        
        # Variantlarni solishtirish
        variant_mapping = {
            'a': test.varianti_a.lower(),
            'b': test.varianti_b.lower(),
            'c': test.varianti_c.lower(), 
            'd': test.varianti_d.lower()
        }
        
        user_variants = [variant_mapping.get(key, '') for key in user_selected_keys]
        correct_variants = [variant_mapping.get(key, '') for key in correct_answers_keys]
        
        print(f"DEBUG бисёрҷавоба: Foydalanuvchi variantlari: {user_variants}")
        print(f"DEBUG бисёрҷавоба: To'g'ri variantlar: {correct_variants}")
        
        # Agar hech narsa tanlanmagan bo'lsa
        if not user_selected_keys:
            print("DEBUG бисёрҷавоба: ❌ Hech narsa tanlanmagan - 0 ball")
            return 0, False
        
        # To'g'ri javoblar soni (matnlar bo'yicha)
        user_set = set(user_variants)
        correct_set = set(correct_variants)
        correct_count = len(user_set.intersection(correct_set))
        total_correct = len(correct_set)
        
        print(f"DEBUG бисёрҷавоба: To'g'ri javoblar soni: {correct_count}/{total_correct}")
        
        # Foiz hisoblash
        percentage = (correct_count / total_correct) * 100 if total_correct > 0 else 0
        
        print(f"DEBUG бисёрҷавоба: Foiz: {percentage}%")
        
        # Ball berish
        if percentage == 100:
            print("DEBUG бисёрҷавоба: ✅ 100% TO'G'RI! 2 ball")
            return 2, True
        elif percentage >= 50:
            print("DEBUG бисёрҷавоба: ✅ 50%+ TO'G'RI! 1 ball")
            return 1, True
        else:
            print("DEBUG бисёрҷавоба: ❌ 50%- NOTO'G'RI! 0 ball")
            return 0, False

    elif test.namudi_test == "муофиқоварӣ":
        # Muofiqovari test o'zgarmaydi
        correct_str = (test.durust or "").strip()
        print(f"DEBUG муофиқоварӣ: To'g'ri javob string: '{correct_str}'")
        
        correct_pairs = {}
        for pair in correct_str.split(','):
            pair = pair.strip()
            if '-' in pair:
                left, right = pair.split('-', 1)
                correct_pairs[left.strip()] = right.strip().upper()
        
        total_pairs = len(correct_pairs)
        print(f"DEBUG муофиқоварӣ: To'g'ri moslamalar: {correct_pairs}")
        
        if total_pairs == 0:
            print("DEBUG муофиқоварӣ: ❌ To'g'ri javoblar yo'q - 0 ball")
            return 0, False
        
        correct_count = 0
        for i in ['1', '2', '3', '4']:
            user_answer = post_data.get(f'match_{i}', '').strip().upper()
            correct_answer = correct_pairs.get(i, '')
            
            print(f"DEBUG муофиқоварӣ: {i} -> Foydalanuvchi: '{user_answer}', To'g'ri: '{correct_answer}'")
            
            if user_answer == correct_answer:
                correct_count += 1
                print(f"DEBUG муофиқоварӣ: ✅ {i} mos keldi")
            else:
                print(f"DEBUG муофиқоварӣ: ❌ {i} mos kelmadi")
        
        percentage = (correct_count / total_pairs) * 100
        print(f"DEBUG муофиқоварӣ: Mos kelganlar: {correct_count}/{total_pairs}")
        print(f"DEBUG муофиқоварӣ: Foiz: {percentage}%")
        
        if percentage == 100:
            print("DEBUG муофиқоварӣ: ✅ 100% TO'G'RI! 2 ball")
            return 2, True
        elif percentage >= 50:
            print("DEBUG муофиқоварӣ: ✅ 50%+ TO'G'RI! 1 ball")
            return 1, True
        else:
            print("DEBUG муофиқоварӣ: ❌ 50%- NOTO'G'RI! 0 ball")
            return 0, False
    
    print("DEBUG: Test turi aniqlanmadi - 0 ball")
    return 0, False

@student_login_required
def finish_view(request, student_id):
    print(f"🎯 REAL-TIME AI: finish_view ISHGA TUSHDI - student_id: {student_id}")
    
    # Session tekshirish
    if request.session.get('student_id') != student_id:
        print("❌ DEBUG: Session noto'g'ri")
        return redirect('login')
    
    try:
        # Studentni olish
        student = Students.objects.get(id_student=student_id)
        print(f"✅ REAL-TIME: Student topildi: {student.fullname}")
        
        # Eng so'nggi attemptni topish
        attempts = Attempts.objects.filter(id_student=student).order_by('-attempt_date')
        if not attempts.exists():
            print("❌ DEBUG: Attemptlar yo'q")
            return render(request, "error.html", {"xabar": "Ҳеҷ кадон тест топширилмаган!"})
        
        latest_attempt = attempts.first()
        print(f"✅ REAL-TIME: So'nggi attempt: {latest_attempt.id_attempt}")
        
        # Examni topish
        exam = Examho.objects.filter(id_fan=latest_attempt.id_test.id_mavzu.id_fan).first()
        if not exam:
            print("❌ DEBUG: Exam topilmadi")
            return render(request, "error.html", {"xabar": "Имтиҳон маълумотлари топилмади!"})
        
        print(f"✅ REAL-TIME: Exam topildi: {exam.id_fan.nom}")
        
        # 1. 📊 AVVAL DATASETNI YANGILASH
        print("🔄 REAL-TIME: Dataset yangilanmoqda...")
        from .ai_recommender.data_collector import create_all_students_dataset
        df = create_all_students_dataset()
        
        if df is None:
            print("⚠️ REAL-TIME: Dataset yangilash muvaffaqiyatsiz, mavjud dataset ishlatilmoqda")
            # Mavjud datasetni ishlatish
            try:
                import pandas as pd
                df = pd.read_csv('all_students_dataset.csv')
                print(f"✅ Mavjud dataset yuklandi: {len(df)} qator")
            except:
                df = None
        
        if df is not None:
            print(f"✅ REAL-TIME: Dataset mavjud - {len(df)} qator, {df['student_id'].nunique()} talaba")
        else:
            print("❌ REAL-TIME: Dataset umuman topilmadi")
        
        # 2. 🤖 BACKGROUND DA TEZ MODEL O'QITISH
        print("🔄 REAL-TIME: Tez model yangilanmoqda (background)...")
        import threading
        
        def train_async():
            try:
                from django.core.management import call_command
                call_command('train_model', '--epochs', '15', '--batch_size', '16')
                print("✅ BACKGROUND: Model muvaffaqiyatli yangilandi")
            except Exception as e:
                print(f"❌ BACKGROUND: Model yangilash xatosi: {e}")
        
        # Background da model o'qitish
        train_thread = threading.Thread(target=train_async)
        train_thread.daemon = True
        train_thread.start()
        
        # 3. 🎯 AI TAVSIYALAR - ASOSIY QISMI
        print("🔍 REAL-TIME: AI tavsiyalar olinmoqda...")
        
        # AI recommender import qilish
        try:
            from .ai_recommender.predictor import TensorFlowStudentPredictor
            print("✅ AI predictor import qilindi")
            
            predictor = TensorFlowStudentPredictor()
            print("✅ Predictor obyekti yaratildi")
            
            # Model holatini tekshirish
            model_loaded = predictor.model is not None and predictor.scaler is not None
            print(f"🔍 Model yuklangan: {model_loaded}")
            print(f"🔍 Model: {predictor.model is not None}")
            print(f"🔍 Scaler: {predictor.scaler is not None}")
            
            ai_recommendations = []
            if model_loaded:
                print("🎯 Model bilan tavsiyalar olinmoqda...")
                ai_recommendations = predictor.get_recommendations(student_id)
                print(f"✅ {len(ai_recommendations)} ta tavsiya olindi")
                
                # Tavsiyalarni batafsil log qilish - BACKSLASHSIZ
                for i, rec in enumerate(ai_recommendations):
                    mavzu_nomi = rec.get('mavzu_nomi', 'NOMA LUM')
                    weakness_score = rec.get('weakness_score', 'NOMA LUM')
                    real_pred = rec.get('real_prediction', False)
                    
                    print(f"📋 Tavsiya {i+1}:")
                    print(f"   - Mavzu: {mavzu_nomi}")
                    print(f"   - Weakness: {weakness_score}%")
                    print(f"   - Real: {real_pred}")
            else:
                print("❌ Model yuklanmagan, tavsiyalar olinmaydi")
                ai_recommendations = []
                
        except Exception as e:
            print(f"❌ AI tavsiyalar xatosi: {e}")
            import traceback
            traceback.print_exc()
            ai_recommendations = []
        
        # 4. 📊 STATISTIKALARNI HISOBLASH
        print("📊 REAL-TIME: Statistikalar hisoblanmoqda...")
        tests = Testho.objects.filter(id_mavzu__id_fan=exam.id_fan)
        student_attempts = Attempts.objects.filter(id_student=student, id_test__in=tests)
        
        total_questions = min(exam.adadi_test, len(tests))
        correct_answers = student_attempts.filter(oyo_durustmi=1).count()
        total_score = sum(attempt.bali_girifta for attempt in student_attempts)
        max_possible_score = total_questions * 2
        percentage = (total_score / max_possible_score * 100) if max_possible_score > 0 else 0
        
        print(f"📊 REAL-TIME: Natijalar - {total_score}/{max_possible_score} ({percentage:.1f}%)")
        
        # 5. 📝 CONTEXT YARATISH - ANIQLASHTIRILGAN
        print("📝 CONTEXT YARATILMOQDA...")
        
        context = {
            "student": student,
            "exam": exam,
            "total_questions": total_questions,
            "correct_answers": correct_answers,
            "total_score": total_score,
            "max_possible_score": max_possible_score,
            "percentage": percentage,
            "ai_recommendations": ai_recommendations,
            "has_ai_suggestions": len(ai_recommendations) > 0,
            "real_time_ai": True
        }
        
        # CONTEXTNI TEKSHIRISH
        print("🔍 YAKUNIY CONTEXT TEKSHIRILMOQDA:")
        print(f"  - student: {context.get('student', 'YOQ')}")
        print(f"  - exam: {context.get('exam', 'YOQ')}")
        print(f"  - total_score: {context.get('total_score', 'YOQ')}")
        print(f"  - ai_recommendations: {len(context.get('ai_recommendations', []))} ta")
        print(f"  - has_ai_suggestions: {context.get('has_ai_suggestions', 'YOQ')}")
        print(f"  - real_time_ai: {context.get('real_time_ai', 'YOQ')}")
        
        # AI tavsiyalarini alohida tekshirish
        ai_recs = context.get('ai_recommendations', [])
        print(f"🔍 AI tavsiyalar ro'yxati: {type(ai_recs)}")
        print(f"🔍 AI tavsiyalar uzunligi: {len(ai_recs)}")
        if ai_recs:
            for i, rec in enumerate(ai_recs):
                print(f"🔍 Tavsiya {i}: {rec}")
        
        print("✅ REAL-TIME AI: Context yaratildi, template ga o'tkazilmoqda...")
        return render(request, "finish.html", context)
        
    except Exception as e:
        print(f"❌ REAL-TIME xatolik: {e}")
        import traceback
        traceback.print_exc()
        
        return render(request, "error.html", {
            "xabar": f"Tizimda xatolik: {str(e)}"
        })
@student_login_required
def student_test_view(request, student_id, exam_id):
    # 0) Sessiondagi student_id ni tekshirish
    if request.session.get('student_id') != student_id:
        messages.error(request, "Сессия нодуруст аст!")
        return redirect('login')

    # 1) Load student and exam
    student = get_object_or_404(Students, id_student=student_id)
    exam = get_object_or_404(Examho, id_exam=exam_id)

    # 2) Group check
    if student.id_guruh_id != exam.id_guruh_id:
        return render(request, "error.html", {"xabar": "Ба шумо имтиҳон монда нашудааст!"})

    # 3) REAL VAQT TEKSHIRISH
    now = timezone.localtime(timezone.now()) + timedelta(hours=5)
    exam_start = timezone.localtime(exam.sana)
    exam_end = exam_start + timedelta(minutes=exam.vaqt_daqiqa)

    if now < exam_start:
        minutes_until_start = int((exam_start - now).total_seconds() / 60)
        return render(request, "error.html", {"xabar": f"Имтиҳон ҳанӯз оғоз нашудааст! {minutes_until_start} дақиқа қолд."})
    if now > exam_end:
        return render(request, "error.html", {"xabar": "Имтиҳон тамом шуд!"})

    # 4) Session-based timing
    sess_key = f"exam_start_{exam_id}_{student_id}"
    if sess_key not in request.session:
        request.session[sess_key] = timezone.now().timestamp()
        request.session.modified = True
    try:
        exam_session_start_ts = float(request.session.get(sess_key))
    except Exception:
        request.session[sess_key] = timezone.now().timestamp()
        request.session.modified = True
        exam_session_start_ts = timezone.now().timestamp()

    session_end_ts = exam_session_start_ts + (exam.vaqt_daqiqa * 60)
    now_ts = timezone.now().timestamp()
    seconds_left = int(session_end_ts - now_ts)

    # 5) Статистика (барои панел)
    all_tests_this_subject = Testho.objects.filter(id_mavzu__id_fan=exam.id_fan)
    attempts = Attempts.objects.filter(id_student=student, id_test__in=all_tests_this_subject)
    total_score = sum(a.bali_girifta for a in attempts)
    correct_answers = attempts.filter(oyo_durustmi=1).count()
    wrong_answers = attempts.filter(oyo_durustmi=0).count()

    # 6) Агар вақт тамом
    if seconds_left <= 0:
        request.session.pop(sess_key, None)
        request.session.modified = True
        total_questions = min(exam.adadi_test, all_tests_this_subject.count())
        max_possible_score = total_questions * 2
        return redirect('finish_view', student_id=student_id)

    # 7) Рӯйхати балансии тестҳо (40/30/30) — нигоҳдорӣ дар session
    plan_key = f"exam_plan_{exam_id}_{student_id}"
    if plan_key not in request.session:
        selected_ids = get_balanced_random_test_ids(exam, student)
        if not selected_ids:
            return render(request, "error.html", {"xabar": "Барои ин фан тестҳо мавҷуд нест."})
        request.session[plan_key] = selected_ids
        request.session.modified = True

    plan_ids = list(request.session.get(plan_key, []))
    if not plan_ids:
        return render(request, "error.html", {"xabar": "Нақшаи тестҳо холист."})

    # IDs-и аллакай супоришуда
    done_ids = set(Attempts.objects.filter(
        id_student=student, id_test_id__in=plan_ids
    ).values_list('id_test_id', flat=True))

    # Боқимонда
    remaining_ids = [tid for tid in plan_ids if tid not in done_ids]

    # Агар ҳама супорида шудааст → finish
    if not remaining_ids or len(done_ids) >= min(len(plan_ids), int(exam.adadi_test)):
        request.session.pop(plan_key, None)
        request.session.pop(sess_key, None)
        request.session.modified = True

        total_questions = min(exam.adadi_test, len(plan_ids))
        max_possible_score = total_questions * 2
        return redirect('finish_view', student_id=student_id)
    # 8) Навбатии ҷорӣ
    current_test = get_object_or_404(Testho, id_test=remaining_ids[0])

    # 9) Қабул ва баҳодиҳӣ
    if request.method == "POST":
        score, is_correct = calculate_score(current_test, request.POST)

        # Захира кардани ҷавоби корбар
        typ = (current_test.namudi_test or "").strip()
        user_answer_store = ""
        if typ == "одӣ":
            user_answer_store = request.POST.get("answer", "").strip()
        elif typ == "бисёрҷавоба":
            selected = []
            for opt in ['a', 'b', 'c', 'd']:
                if request.POST.get(f"answer_{opt}"):
                    selected.append(opt)
            user_answer_store = json.dumps(selected, ensure_ascii=False)
        elif typ == "муофиқоварӣ":
            user_map = {}
            for opt in ['a', 'b', 'c', 'd']:
                v = request.POST.get(f"match_{opt}")
                if v:
                    user_map[opt.upper()] = v.strip()
            user_answer_store = json.dumps(user_map, ensure_ascii=False)

        Attempts.objects.create(
            id_student=student,
            id_test=current_test,
            javobi_donishju=user_answer_store or "",
            oyo_durustmi=1 if is_correct else 0,
            bali_girifta=score,
            attempt_date=timezone.now()
        )
        return redirect('student_test', student_id=student_id, exam_id=exam_id)

    # 10) Рендер
    jami = min(int(exam.adadi_test), len(plan_ids))
    raqam = len(done_ids) + 1
    return render(request, "student_test.html", {
        "student": student,
        "exam": exam,
        "test": current_test,
        "raqam": raqam,
        "jami": jami,
        "seconds_left": seconds_left,
        "total_score": total_score,
        "correct_answers": correct_answers,
        "wrong_answers": wrong_answers,
    })
@student_login_required
def student_stats_api(request, student_id, exam_id):
    """Talaba statistikasi API"""
    student = get_object_or_404(Students, id_student=student_id)
    exam = get_object_or_404(Examho, id_exam=exam_id)
    
    tests = Testho.objects.filter(id_mavzu__id_fan=exam.id_fan)
    attempts = Attempts.objects.filter(id_student=student, id_test__in=tests)
    
    total_score = sum(attempt.bali_girifta for attempt in attempts)
    correct_count = attempts.filter(oyo_durustmi=1).count()
    
    return JsonResponse({
        'total_score': total_score,
        'correct_count': correct_count,
        'total_attempts': attempts.count()
    })


