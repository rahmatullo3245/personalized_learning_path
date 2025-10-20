from django.db import models

class Attempts(models.Model):
    id_attempt = models.AutoField(primary_key=True)
    id_student = models.ForeignKey('Students', models.DO_NOTHING, db_column='id_student')
    id_test = models.ForeignKey('Testho', models.DO_NOTHING, db_column='id_test')
    javobi_donishju = models.CharField(max_length=300)
    oyo_durustmi = models.IntegerField()
    bali_girifta = models.IntegerField()
    attempt_date = models.DateTimeField()

    class Meta:
        managed = True
        db_table = 'attempts'

class Fakultetho(models.Model):
    id_fakultetho = models.IntegerField(primary_key=True)
    nom = models.CharField(max_length=150)

    class Meta:
        managed = True
        db_table = 'fakultetho'

class Fanho(models.Model):
    id_fan = models.IntegerField(primary_key=True)
    nom = models.CharField(max_length=100)
    kridet = models.FloatField()
    id_kafedra = models.ForeignKey('Kafedraho', models.DO_NOTHING, db_column='id_kafedra')

    class Meta:
        managed = True
        db_table = 'fanho'

class Guruhho(models.Model):
    id_guruh = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=20)
    id_ihtisos = models.ForeignKey('Ihtisosho', models.DO_NOTHING, db_column='id_ihtisos')
    id_fakultet = models.ForeignKey(Fakultetho, models.DO_NOTHING, db_column='id_fakultet')

    class Meta:
        managed = True
        db_table = 'guruhho'

class Ihtisosho(models.Model):
    id_ihtisos = models.IntegerField(primary_key=True)
    nomi_ihtisos = models.CharField(max_length=80)
    kod = models.CharField(max_length=20)
    id_kafedra = models.ForeignKey('Kafedraho', models.DO_NOTHING, db_column='id_kafedra')

    class Meta:
        managed = True
        db_table = 'ihtisosho'

class Kafedraho(models.Model):
    id_kafedra = models.IntegerField(primary_key=True)
    nom = models.CharField(max_length=100)
    id_fakultet = models.ForeignKey(Fakultetho, models.DO_NOTHING, db_column='id_fakultet')

    class Meta:
        managed = True
        db_table = 'kafedraho'

class Mavzuho(models.Model):
    id_mavzu = models.AutoField(primary_key=True)
    id_fan = models.ForeignKey(Fanho, models.DO_NOTHING, db_column='id_fan')
    nom = models.CharField(max_length=80)
    darajai_dushvori = models.IntegerField()
    hafta = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'mavzuho'

class Progress(models.Model):
    id_progress = models.AutoField(primary_key=True)
    id_student = models.ForeignKey('Students', models.DO_NOTHING, db_column='id_student')
    id_fan = models.ForeignKey(Fanho, models.DO_NOTHING, db_column='id_fan')
    sf_1 = models.PositiveIntegerField(db_column='sf-1', blank=True, null=True)
    sf_2 = models.PositiveIntegerField(db_column='sf-2', blank=True, null=True)
    bali_umumiy = models.PositiveIntegerField(blank=True, null=True)
    bali_ustod = models.PositiveIntegerField(blank=True, null=True)
    bahoi_nihoi = models.PositiveIntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'progress'

class Students(models.Model):
    id_student = models.IntegerField(primary_key=True)
    fullname = models.CharField(max_length=100)
    id_guruh = models.ForeignKey(Guruhho, models.DO_NOTHING, db_column='id_guruh')
    phone = models.CharField(max_length=30)
    adress = models.CharField(max_length=80)
    navi_tahsil = models.CharField(max_length=8)
    password = models.CharField(max_length=128, default='123456')

    class Meta:
        managed = True
        db_table = 'students'

class Testho(models.Model):
    id_test = models.AutoField(primary_key=True)
    id_mavzu = models.ForeignKey(Mavzuho, models.DO_NOTHING, db_column='id_mavzu')
    savol = models.CharField(max_length=300)
    namudi_test = models.CharField(max_length=12)
    varianti_a = models.CharField(max_length=300)
    varianti_b = models.CharField(max_length=300)
    varianti_c = models.CharField(max_length=300)
    varianti_d = models.CharField(max_length=300)
    durust = models.CharField(max_length=100)
    darajai_dushvori = models.IntegerField()
    omuzgor = models.CharField(max_length=100)

    class Meta:
        managed = True
        db_table = 'testho'

class Resursho(models.Model):
    id_resurs = models.AutoField(primary_key=True)
    link = models.CharField(max_length=300)
    id_mavzu = models.ForeignKey('Mavzuho', models.DO_NOTHING, db_column='id_mavzu')

    class Meta:
        managed = True
        db_table = 'resursho'

class Examho(models.Model):
    id_exam = models.AutoField(primary_key=True)
    id_guruh = models.ForeignKey('Guruhho', models.DO_NOTHING, db_column='id_guruh')  # Yangi qo'shildi
    id_fan = models.ForeignKey('Fanho', models.DO_NOTHING, db_column='id_fan')  # id_mavzu o'rniga
    omuzgor = models.CharField(max_length=100)
    fakultet = models.ForeignKey('Fakultetho', models.DO_NOTHING, db_column='fakultet')
    adadi_test = models.IntegerField()
    vaqt_daqiqa = models.IntegerField()
    sana = models.DateTimeField()

    class Meta:
        managed = True
        db_table = 'examho'