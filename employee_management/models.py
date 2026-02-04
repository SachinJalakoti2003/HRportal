from datetime import datetime
from django.contrib.auth.hashers import make_password
import mongoengine as me


class UserProfile(me.Document):
    username = me.StringField(required=True, unique=True)
    password = me.StringField(required=True)
    first_name = me.StringField()
    last_name = me.StringField()
    email = me.EmailField()
    phone = me.StringField()
    profile_picture = me.StringField()  # URL stored
    department = me.StringField()
    role = me.StringField()
    join_date = me.DateTimeField()
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "user_profile"
    }


class Employee(me.Document):
    first_name = me.StringField(required=True)
    last_name = me.StringField(required=True)
    email = me.EmailField(unique=True)
    phone = me.StringField()
    position = me.StringField()
    department = me.StringField()
    address = me.StringField()
    date_of_joining = me.DateTimeField()
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "employee"
    }


class HR(me.Document):
    first_name = me.StringField(required=True)
    last_name = me.StringField(required=True)
    email = me.EmailField(unique=True)
    phone = me.StringField()
    position = me.StringField()
    department = me.StringField()
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "HR"
    }


class EmployeeDocument(me.Document):
    employee_id = me.StringField(required=True)
    file_path = me.StringField(required=True)
    file_name = me.StringField(required=True)
    file_type = me.StringField()
    document_category = me.StringField()
    issue_date = me.DateTimeField()
    expiry_date = me.DateTimeField()
    alert_status = me.StringField(default="Active")
    upload_date = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "employee_documents"
    }


class HRDocument(me.Document):
    hr_id = me.StringField(required=True)
    file_path = me.StringField(required=True)
    file_name = me.StringField(required=True)
    file_type = me.StringField()
    document_category = me.StringField()
    issue_date = me.DateTimeField()
    expiry_date = me.DateTimeField()
    alert_status = me.StringField(default="Active")
    upload_date = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "HR_documents"
    }




