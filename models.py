from sqlalchemy import (
    Column, Integer, String, Date, Numeric, ForeignKey, Boolean, CheckConstraint
)
from sqlalchemy.orm import relationship
from database import Base

class AppUser(Base):
    __tablename__ = "app_users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)
    is_blocked = Column(Boolean, default=False, nullable=False)
    master_id = Column(Integer, ForeignKey("masters.id", ondelete="SET NULL"), unique=True, nullable=True)

    master = relationship("Master", back_populates="user_account")

class DeviceType(Base):
    __tablename__ = "device_types"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)

    models = relationship("Model", back_populates="device_type")

class Manufacturer(Base):
    __tablename__ = "manufacturers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)

    models = relationship("Model", back_populates="manufacturer")

class Model(Base):
    __tablename__ = "models"

    id = Column(Integer, primary_key=True, index=True)
    type_id = Column(Integer, ForeignKey("device_types.id", ondelete="RESTRICT"), nullable=False)
    manufacturer_id = Column(Integer, ForeignKey("manufacturers.id", ondelete="RESTRICT"), nullable=False)
    name = Column(String(150), nullable=False)

    device_type = relationship("DeviceType", back_populates="models")
    manufacturer = relationship("Manufacturer", back_populates="models")
    devices = relationship("Device", back_populates="model")

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    fio = Column(String(200), nullable=False, index=True)
    phone = Column(String(30), nullable=False, index=True)
    email = Column(String(120), nullable=True)

    devices = relationship("Device", back_populates="client")

class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="RESTRICT"), nullable=False)
    model_id = Column(Integer, ForeignKey("models.id", ondelete="RESTRICT"), nullable=False)
    serial_number = Column(String(100), unique=True, nullable=False, index=True)

    client = relationship("Client", back_populates="devices")
    model = relationship("Model", back_populates="devices")
    orders = relationship("WorkOrder", back_populates="device")

class Master(Base):
    __tablename__ = "masters"

    id = Column(Integer, primary_key=True, index=True)
    fio = Column(String(200), nullable=False)
    specialization = Column(String(150), nullable=False)

    orders = relationship("WorkOrder", back_populates="master")
    user_account = relationship("AppUser", back_populates="master", uselist=False)

class OrderStatus(Base):
    __tablename__ = "order_statuses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)

    orders = relationship("WorkOrder", back_populates="status")

class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="RESTRICT"), nullable=False)
    master_id = Column(Integer, ForeignKey("masters.id", ondelete="RESTRICT"), nullable=False)
    status_id = Column(Integer, ForeignKey("order_statuses.id", ondelete="RESTRICT"), nullable=False)
    date_in = Column(Date, nullable=False, index=True)
    date_out = Column(Date, nullable=True)
    total_cost = Column(Numeric(10, 2), default=0.00, nullable=False)

    __table_args__ = (
        CheckConstraint("total_cost >= 0", name="check_order_total_cost_positive"),
    )

    device = relationship("Device", back_populates="orders")
    master = relationship("Master", back_populates="orders")
    status = relationship("OrderStatus", back_populates="orders")
    warranty = relationship("WarrantyCard", back_populates="order", uselist=False, cascade="all, delete-orphan")
    performed_works = relationship("PerformedWork", back_populates="order", cascade="all, delete-orphan")
    used_parts = relationship("UsedPart", back_populates="order", cascade="all, delete-orphan")

class WarrantyCard(Base):
    __tablename__ = "warranty_cards"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    issue_date = Column(Date, nullable=False)
    warranty_months = Column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("warranty_months > 0", name="check_warranty_months_positive"),
    )

    order = relationship("WorkOrder", back_populates="warranty")

class Work(Base):
    __tablename__ = "works"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    price = Column(Numeric(10, 2), nullable=False)

    __table_args__ = (
        CheckConstraint("price >= 0", name="check_work_price_positive"),
    )

    performed_works = relationship("PerformedWork", back_populates="work")

class PerformedWork(Base):
    __tablename__ = "performed_works"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False)
    work_id = Column(Integer, ForeignKey("works.id", ondelete="RESTRICT"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="check_performed_work_qty_positive"),
    )

    order = relationship("WorkOrder", back_populates="performed_works")
    work = relationship("Work", back_populates="performed_works")

class Part(Base):
    __tablename__ = "parts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    stock_quantity = Column(Integer, default=0, nullable=False)

    __table_args__ = (
        CheckConstraint("price >= 0", name="check_part_price_positive"),
        CheckConstraint("stock_quantity >= 0", name="check_part_stock_non_negative"),
    )

    used_parts = relationship("UsedPart", back_populates="part")

class UsedPart(Base):
    __tablename__ = "used_parts"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False)
    part_id = Column(Integer, ForeignKey("parts.id", ondelete="RESTRICT"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="check_used_part_qty_positive"),
    )

    order = relationship("WorkOrder", back_populates="used_parts")
    part = relationship("Part", back_populates="used_parts")
