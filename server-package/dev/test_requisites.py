import unittest
from types import SimpleNamespace
from requisites import parse_requisites,CUSTOMER_LABELS
from test_bot import FakeBot

class RequisitesTests(unittest.TestCase):
    def test_orginfo_full_copy_no_founder_or_codes(self):
        text='''Asosiy sahifa
"NAMUNA" mas’uliyati cheklangan jamiyati
Официальное название организации
"NAMUNA" mas’uliyati cheklangan jamiyati
Краткое название организации
NAMUNA
Ro‘yxatdan o‘tgan sana
01.01.2020
STIR
123456789
THSHT
152
IFUT
12345
Ustav fondi
100 000 000,00 UZS
Kontakt ma’lumotlar
Elektron pochta
test@example.test
Telefon raqami
901234567, 907654321
Manzili
Toshkent shahri,
namuna ko‘chasi, 1-uy
Barqarorlik reytingi
Toifa
Quyi
Boshqaruv ma’lumotlari
Rahbar
NAMUNA RAHBAR
Ta’sischilar
BOSHQA ODAM
100.00 %
Eslatma
Ma’lumot eski bo‘lishi mumkin.'''
        r,w=parse_requisites(text)
        self.assertEqual(r['name'],'"NAMUNA" mas’uliyati cheklangan jamiyati')
        self.assertEqual(r['inn'],'123456789');self.assertEqual(r['director'],'NAMUNA RAHBAR')
        self.assertEqual(r['address'],'Toshkent shahri, namuna ko‘chasi, 1-uy')
        self.assertEqual(r['phone'],'+998901234567');self.assertTrue(w)
        self.assertNotIn('account',r);self.assertNotIn('mfo',r)
    def test_inline_fields_and_leading_zeroes(self):
        r,w=parse_requisites('Firma nomi: TEST MCHJ; STIR: 123456789; Manzil: Toshkent; Bank: TEST BANK; Hisob raqami: 00208000123456789012; MFO: 00123')
        self.assertEqual(r['account'],'00208000123456789012');self.assertEqual(r['mfo'],'00123')
        self.assertEqual(r['name'],'TEST MCHJ');self.assertEqual(r['address'],'Toshkent')
    def test_cyrillic_and_escaped_newlines(self):
        r,w=parse_requisites('Наименование: ТЕСТ ООО\\nИНН: 123456789\\nАдрес: Ташкент\\nРуководитель: ТЕСТ РАХБАР\\nТелефон: +998 90 123 45 67\\nМФО: 00001')
        self.assertEqual(r['director'],'ТЕСТ РАХБАР');self.assertEqual(r['mfo'],'00001')
    def test_conflicting_inn_is_not_guessed(self):
        r,w=parse_requisites('STIR: 123456789\nSTIR: 987654321')
        self.assertNotIn('inn',r);self.assertTrue(w)
    def test_pinfl_invalid_numbers_and_founder_ignored(self):
        r,w=parse_requisites('JSHSHIR: 12345678901234\nIFUT: 12345\nTa’sischilar\nTA’SISCHI MCHJ\n100%\nSTIR: 12345678901234\nMFO: 123456')
        self.assertEqual(r,{})
    def test_limits_and_unlabelled_noise(self):
        self.assertEqual(parse_requisites('Tasodifiy matn 12345')[0],{})
        for text in ['', 'x'*20001,None]:
            with self.assertRaises(ValueError):parse_requisites(text)
    def test_extraction_is_private_read_only_and_targeted(self):
        b=FakeBot();b.accounts.set_owner(1);b.billing.ensure(1)
        spec=SimpleNamespace(id='sp_r_1',special=True,fields=[{'id':k} for k in CUSTOMER_LABELS],validate=lambda key,value:value)
        b.mini.spec=lambda ident,owner=None:spec
        ident=b.mini.create(1,'sp_r_1');before=b.mini.row(1,ident)
        r=b.mini.extract(1,ident,'STIR: 123456789\nMFO: 00123')
        self.assertEqual(r['answers'],{'inn':'123456789','mfo':'00123'})
        self.assertEqual(b.mini.row(1,ident),before);self.assertFalse(b.mini.pending());self.assertFalse(b.documents)
        with self.assertRaises(PermissionError):b.mini.extract(2,ident,'STIR: 123456789')
    def test_ordinary_form_is_not_customer_import(self):
        b=FakeBot();b.billing.ensure(1);ident=b.mini.create(1)
        with self.assertRaises(ValueError):b.mini.extract(1,ident,'STIR: 123456789')

if __name__=='__main__':unittest.main()
