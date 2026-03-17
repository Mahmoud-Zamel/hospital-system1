import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import os

# إعداد قاعدة البيانات (تعمل محلياً وعلى السحابة)
# استخدام SQLite لتخزين البيانات بشكل دائم
db_file = 'hospital_data.db'
engine = create_engine(f'sqlite:///{db_file}')

# إعداد الصفحة
st.set_page_config(page_title="نظام إدارة الأجهزة الطبية", page_icon="🏥", layout="wide")

# عنوان التطبيق
st.title("🏥 نظام إدارة الأجهزة الطبية")
st.markdown("---")

# إنشاء الجداول إذا لم تكن موجودة
def init_db():
    with engine.connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            serial TEXT UNIQUE,
            department TEXT,
            status TEXT DEFAULT 'يعمل',
            purchase_date DATE,
            notes TEXT
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS maintenance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER,
            date DATE,
            description TEXT,
            technician TEXT,
            cost REAL,
            FOREIGN KEY(device_id) REFERENCES devices(id)
        )
        """)
init_db()

# القائمة الجانبية
menu = st.sidebar.selectbox("القائمة", ["الرئيسية (الأجهزة)", "سجلات الصيانة", "تصدير البيانات"])

# --- صفحة إدارة الأجهزة ---
if menu == "الرئيسية (الأجهزة)":
    st.header("إضافة جهاز جديد")
    
    # تقسيم الشاشة لأعمدة
    col1, col2, col3 = st.columns(3)
    
    with col1:
        d_name = st.text_input("اسم الجهاز *")
        d_serial = st.text_input("الرقم التسلسلي")
    
    with col2:
        d_dept = st.text_input("القسم / الموقع")
        d_status = st.selectbox("الحالة", ["يعمل", "معطل", "تحت الصيانة", "مخزون"])
    
    with col3:
        d_date = st.date_input("تاريخ الشراء")
        d_notes = st.text_area("ملاحظات")

    if st.button("💾 حفظ الجهاز", use_container_width=True):
        if d_name:
            try:
                df_new = pd.DataFrame({
                    'name': [d_name], 'serial': [d_serial], 
                    'department': [d_dept], 'status': [d_status],
                    'purchase_date': [d_date], 'notes': [d_notes]
                })
                df_new.to_sql('devices', engine, if_exists='append', index=False)
                st.success("✅ تم إضافة الجهاز بنجاح!")
                st.rerun()
            except Exception as e:
                st.error(f"خطأ: {e} (ربما الرقم التسلسلي مكرر)")
        else:
            st.warning("يرجى إدخال اسم الجهاز")

    st.markdown("---")
    st.header("📋 قائمة الأجهزة المسجلة")
    
    # عرض البيانات
    df_devices = pd.read_sql("SELECT * FROM devices", engine)
    
    # فلترة
    search = st.text_input("🔍 بحث عن جهاز...")
    if search:
        df_devices = df_devices[df_devices.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)]
    
    st.dataframe(df_devices, use_container_width=True, hide_index=True)

# --- صفحة الصيانة ---
elif menu == "سجلات الصيانة":
    st.header("🔧 تسجيل عطل / صيانة")
    
    devices_df = pd.read_sql("SELECT id, name FROM devices", engine)
    device_options = devices_df['name'].tolist()
    device_ids = devices_df['id'].tolist()
    
    selected_device = st.selectbox("اختر الجهاز", device_options)
    
    col1, col2 = st.columns(2)
    with col1:
        m_date = st.date_input("تاريخ الصيانة")
        m_tech = st.text_input("اسم الفني")
    with col2:
        m_cost = st.number_input("التكلفة", min_value=0.0)
        m_desc = st.text_area("وصف العطل / الإصلاح")
        
    if st.button("تسجيل الصيانة"):
        dev_id = device_ids[device_options.index(selected_device)]
        df_m = pd.DataFrame({
            'device_id': [dev_id], 'date': [m_date], 
            'description': [m_desc], 'technician': [m_tech], 'cost': [m_cost]
        })
        df_m.to_sql('maintenance', engine, if_exists='append', index=False)
        st.success("تم تسجيل الصيانة بنجاح")
        st.rerun()
        
    st.markdown("---")
    st.header("سجل الصيانات")
    df_maint = pd.read_sql("""
        SELECT maintenance.date, devices.name, maintenance.description, maintenance.technician, maintenance.cost 
        FROM maintenance 
        JOIN devices ON maintenance.device_id = devices.id
        ORDER BY maintenance.date DESC
    """, engine)
    st.dataframe(df_maint, use_container_width=True)

# --- صفحة التصدير ---
elif menu == "تصدير البيانات":
    st.header("📥 تصدير التقارير (Excel)")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📄 تصدير قائمة الأجهزة", use_container_width=True):
            df = pd.read_sql("SELECT * FROM devices", engine)
            df.to_excel("devices_report.xlsx", index=False)
            with open("devices_report.xlsx", "rb") as f:
                st.download_button("⬇️ اضغط هنا للتحميل", f, file_name="devices_report.xlsx")
    
    with col2:
        if st.button("🛠️ تصدير سجل الصيانة", use_container_width=True):
            df = pd.read_sql("SELECT * FROM maintenance", engine)
            df.to_excel("maintenance_report.xlsx", index=False)
            with open("maintenance_report.xlsx", "rb") as f:
                st.download_button("⬇️ اضغط هنا للتحميل", f, file_name="maintenance_report.xlsx")