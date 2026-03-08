
from datetime import datetime
from typing import List

from sqlalchemy import String, ForeignKey, func, text, DateTime, create_engine, Boolean, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, Session
from sqlalchemy.dialects.postgresql import JSONB

from google.cloud.sql.connector import Connector

class Base(DeclarativeBase):
    pass

# products table
class Products(Base):
    __tablename__ = "products"

    product_id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("product_categories.category_id"), nullable=False)
    producer_id: Mapped[int] = mapped_column(ForeignKey("product_producer.producer_id"), nullable=False)
    model_id: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=True)
    attributes: Mapped[dict] = mapped_column(JSONB, nullable=True)
    pdf_url: Mapped[str] = mapped_column(String, nullable=True)
    images: Mapped[dict] = mapped_column(JSONB, nullable=True)
    rohs_compliant: Mapped[bool] = mapped_column(Boolean, nullable=True)
    reach_compliant: Mapped[bool] = mapped_column(Boolean, nullable=True)
    ul_comparable: Mapped[bool] = mapped_column(Boolean, nullable=True)
    current_version: Mapped[int] = mapped_column(ForeignKey("product_version.version_id"), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
                                        DateTime(timezone=True),
                                        server_default=func.now(),
                                        onupdate=func.now(),
                                        nullable=False)
# product_categories table
class ProductCategories(Base):
    __tablename__ = "product_categories"

    category_id: Mapped[int] = mapped_column(primary_key=True)
    category_name: Mapped[String] = mapped_column(String, nullable=False)
    sub_category: Mapped[String] = mapped_column(String, nullable=True)

# product_producer table
class ProductProducer(Base):
    __tablename__ = "product_producer"

    producer_id: Mapped[int] = mapped_column(primary_key=True)
    producer_string: Mapped[String] = mapped_column(String, nullable=False)
    role: Mapped[String] = mapped_column(String, nullable=True)

# producer_version table 
class ProductVersion(Base):
    __tablename__ = "product_version"

    version_id: Mapped[int] = mapped_column(primary_key=True)
    model_id: Mapped[int] = mapped_column(String, nullable=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=True)
    snapshot_data: Mapped[dict] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), 
                                                server_default=func.now()
                                                )
    
# channe_product_visibility table
class ChannelProductVisibility(Base): 
    __tablename__ = "channel_product_visibility"

    id : Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channel_publications.channel_id"), nullable=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.product_id"), nullable=True)
    visible_version: Mapped[int] = mapped_column(ForeignKey("product_version.version_id"), nullable=True)
    last_synced_at: Mapped[datetime] = mapped_column(
                                        DateTime(timezone=True),
                                        server_default=func.now(),
                                        onupdate=func.now(),
                                        nullable=False)

# channel_publications table
class ChannelPublications(Base):
    __tablename__ = "channel_publications"

    channel_id: Mapped[int] = mapped_column(primary_key=True)
    channel_name: Mapped[String] = mapped_column(String, nullable=False)
    api_key: Mapped[int] = mapped_column(Integer, nullable=True)
    owner_id: Mapped[String] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), 
                                                server_default=func.now()
                                                )



## creates connection with these models (table)
INSTANCE_CONNECTION_NAME = "" ## fill in connection name
connector = Connector()
def getconn():
    # The connector uses the Instance Name to find the server securely
    conn = connector.connect(
        INSTANCE_CONNECTION_NAME, 
        "pg8000",
        user='', ## fill in the user
        password='',  ## fill in the password for the user
        db='tglobal_products_all'
    )
    return conn

engine = create_engine("postgresql+pg8000://", 
    creator = getconn, 
    echo=True)

# Create a session
session = Session(engine)
#session = sessionmaker(bind=engine)

Base.metadata.create_all(engine)




