import random
from datetime import timedelta
import bcrypt
from faker import Faker
from database import Base, engine_admin, setup_database_security_and_triggers, SessionLocal
from models import (
    AppUser, DeviceType, Manufacturer, Model, Client, Device,
    Master, OrderStatus, WorkOrder, WarrantyCard, Work,
    PerformedWork, Part, UsedPart
)

fake = Faker("ru_RU")

def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def run_seed():
    print("1. Создание таблиц в PostgreSQL...")
    Base.metadata.drop_all(bind=engine_admin)
    Base.metadata.create_all(bind=engine_admin)

    print("2. Настройка прав доступа, функций и триггэров...")
    setup_database_security_and_triggers()

    db = SessionLocal()
    try:
        print("3. Заполнение справочников...")
        types = [DeviceType(name=n) for n in ["Рмартфон", "Ноутбук", "Планшет", "Моноблок", "Смарт-часы", "Игровая консоль"]]
        db.add_all(types)

        manufs = [Manufacturer(name=n) for n in ["Apple", "Samsung", "Xiaomi", "Asus", "Lenovo", "Sony", "HP", "Honor"]]
        db.add_all(manufs)

        statuses = [OrderStatus(name=n) for n in ["Принят", "Диагностика", "В работе", "Готов к выдаче", "Выдан", "Отказ от ремонта"]]
        db.add_all(statuses)
        db.flush()

        model_names = [
            "iPhone 13", "iPhone 14 Pro", "iPhone 15", "Galaxy S23", "Galaxy A54",
            "Redmi Note 12", "ROG Strix G15", "ThinkPad X1", "PlayStation 5",
            "iPad Air 5", "MateBook D15", "Pavilion 15", "MagicBook 14", "Watch Series 9"
        ]
        models = []
        for m_name in model_names:
            models.append(Model(
                type_id=random.choice(types).id,
                manufacturer_id=random.choice(manufs).id,
                name=m_name
            ))
        db.add_all(models)

        works_data = [
            ("Комплексная диагностика", 800),
            ("Замена дисплейного модуля", 3500),
            ("Замена аккумуляторной батареи", 1800),
            ("Чистка системы охлаждения с заменой термопасты", 2200),
            ("Восстановление после попадания влаги", 4500),
            ("Замена разщёма зарядки", 1900),
            ("Переустановка ОС и настройка ПО", 1500),
            ("Пайка цепей питания материнской платы", 5500),
            ("Замена динамика или микрофона", 1400),
            ("Замена клавиатуры", 2500)
        ]
        works = [Work(name=n, price=p) for n, p in works_data]
        db.add_all(works)

        parts_data = [
            ("Дисплей OLED оригинальный", 7500, 45),
            ("Аккумулятор Li-Ion повышенной ёмкости", 2400, 80),
            ("Шлейф разщёма питания", 950, 120),
            ("Термопаста Arctic MX-4 (шприц)", 600, 60),
            ("Контроллер питания U2", 1800, 35),
            ("Динамик полифонический", 700, 90),
            ("Клавиатура с подсветкой", 3100, 25),
            ("Кулер системы охлаждения", 1600, 40),
            ("Защитное стекло 3D", 400, 200),
            ("Модуль основной камеры", 4800, 18)
        ]
        parts = [Part(name=n, price=p, stock_quantity=500) for n, p, q in parts_data]
        db.add_all(parts)

        masters_data = [
            ("Иванов Алексей Сергеевич", "Ремонт смартфонов и планшетов"),
            ("Петров Дмитрий Андреевич", "Компонентный ремонт ноутбуков"),
            ("Смирнов Максим Викторович", "Пайка BGA и восстановление плат"),
            ("Козлов Артём Николаевич", "Программный ремонт и диагностика"),
            ("Соколов Евгений Павлович", "Ремонт игровых консолей и моноблоков")
        ]
        masters = [Master(fio=f, specialization=s) for f, s in masters_data]
        db.add_all(masters)
        db.flush()

        print("4. Создание учётных записей пользователей (Задание 1)...")
        users = [
            AppUser(username="admin", password_hash=hash_password("admin123"), role="admin", is_blocked=False),
            AppUser(username="priem", password_hash=hash_password("priem123"), role="receptionist", is_blocked=False),
            AppUser(username="master", password_hash=hash_password("master123"), role="master", is_blocked=False, master_id=masters[0].id),
            AppUser(username="blocked_user", password_hash=hash_password("12345"), role="master", is_blocked=True, master_id=masters[1].id),
        ]
        db.add_all(users)

        print("5. Генерация клиентов и устройств (Faker)...")
        clients = []
        for _ in range(350):
            clients.append(Client(
                fio=fake.name(),
                phone=fake.phone_number(),
                email=fake.email()
            ))
        db.add_all(clients)
        db.flush()

        devices = []
        for i in range(500):
            devices.append(Device(
                client_id=random.choice(clients).id,
                model_id=random.choice(models).id,
                serial_number=f"SN-{fake.bothify(text='??######')}-{1000+i}"
            ))
        db.add_all(devices)
        db.flush()

        print("6. Генерация 1 100 заказ-нарядов, работ, запчастей и гарантий...")
        orders = []
        for _ in range(1100):
            d_in = fake.date_between(start_date="-1y", end_date="today")
            st = random.choice(statuses)
            d_out = d_in + timedelta(days=random.randint(1, 14)) if st.name in ["Выдан", "Готов к выдаче", "Отказ от ремонта"] else None
            orders.append(WorkOrder(
                device_id=random.choice(devices).id,
                master_id=random.choice(masters).id,
                status_id=st.id,
                date_in=d_in,
                date_out=d_out,
                total_cost=0
            ))
        db.add_all(orders)
        db.flush()

        perf_works = []
        used_parts = []
        warranties = []

        for order in orders:
            for w in random.sample(works, k=random.randint(1, 3)):
                perf_works.append(PerformedWork(order_id=order.id, work_id=w.id, quantity=1))

            if random.random() < 0.7:
                for p in random.sample(parts, k=random.randint(1, 2)):
                    if p.stock_quantity > 5:
                        used_parts.append(UsedPart(order_id=order.id, part_id=p.id, quantity=1))

            if order.date_out is not None and order.status.name == "Выдан":
                warranties.append(WarrantyCard(
                    order_id=order.id,
                    issue_date=order.date_out,
                    warranty_months=random.choice([3, 6, 12])
                ))

        db.add_all(perf_works)
        db.add_all(used_parts)
        db.add_all(warranties)
        db.commit()
        print("БАЗА УСПЕШНО ЗАПОЛНЕНА! Создано 1100 заказов и все справочники.")
    except Exception as e:
        db.rollback()
        print("ОШИБКА:", e)
    finally:
        db.close()

if __name__ == "__main__":
    run_seed()
