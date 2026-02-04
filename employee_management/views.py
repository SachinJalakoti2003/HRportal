import json
import os
import uuid
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.core.files.base import ContentFile
import base64
import requests

from bson import ObjectId
from django.contrib.auth.hashers import check_password, make_password
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import UserProfile, EmployeeDocument, Employee, HR, HRDocument
from .utils import generate_jwt
from .pdf_utils import render_to_pdf, save_pdf
from datetime import datetime, timedelta


# ==============================================================================
#                                USER MANAGEMENT
# ==============================================================================

@csrf_exempt
def create_user_profile(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)

            username = data.get('username')
            password = data.get('password')

            if not username or not password:
                return JsonResponse({"error": "Username & Password required"}, status=400)

            # Check duplicate
            if UserProfile.objects(username=username).first():
                return JsonResponse({"error": "Username already exists"}, status=400)

            # Hash password
            hashed_password = make_password(password)


            # Parse join_date if present
            join_date_str = data.get('join_date')
            join_date = None
            if join_date_str:
                try:
                    # Try ISO format matching the sample data (YYYY-MM-DDTHH:MM:SS)
                    join_date = datetime.strptime(join_date_str, "%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    try:
                         # Fallback for YYYY-MM-DD
                        join_date = datetime.strptime(join_date_str, "%Y-%m-%d")
                    except ValueError:
                        return JsonResponse({"error": "Invalid date format. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS"}, status=400)

            user = UserProfile(
                username=username,
                password=hashed_password,
                first_name=data.get('first_name', ''),
                last_name=data.get('last_name', ''),
                email=data.get('email', ''),
                phone=data.get('phone', ''),
                profile_picture=data.get('profile_picture'),
                department=data.get('department', ''),
                role=data.get('role', ''),
                join_date=join_date
            )

            user.save()

            return JsonResponse({"message": "User registered successfully"}, status=201)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "POST method required"}, status=400)


@csrf_exempt
def login_user(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)

            username = data.get("username") # Can be username or email
            password = data.get("password")

            if not username or not password:
                return JsonResponse({"error": "Username/Email & Password required"}, status=400)

            # Try to find by username first, then email
            user = UserProfile.objects(username=username).first()
            if not user:
                user = UserProfile.objects(email=username).first()

            if not user:
                return JsonResponse({"error": "Invalid credentials"}, status=400)

            if not check_password(password, user.password):
                return JsonResponse({"error": "Invalid credentials"}, status=400)

            # Generate JWT
            token = generate_jwt(user.id)

            return JsonResponse({
                "message": "Login successful",
                "token": token,
                "user_id": str(user.id),
                "username": user.username
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "POST method required"}, status=400)


@csrf_exempt
def update_user(request, user_id):
    if request.method != "PUT":
        return JsonResponse({"error": "PUT method required"}, status=405)

    try:
        # Validate ObjectId
        if not ObjectId.is_valid(user_id):
            return JsonResponse({"error": "Invalid user ID"}, status=400)

        data = json.loads(request.body)

        user = UserProfile.objects(id=ObjectId(user_id)).first()
        if not user:
            return JsonResponse({"error": "User not found"}, status=404)

        # Update fields safely
        user.first_name = data.get("first_name", user.first_name)
        user.last_name = data.get("last_name", user.last_name)
        user.email = data.get("email", user.email)
        user.phone = data.get("phone", user.phone)
        user.department = data.get("department", user.department)
        user.role = data.get("role", user.role)
        user.profile_picture = data.get("profile_picture", user.profile_picture)

        # Update password only if provided
        if data.get("password"):
            user.password = make_password(data["password"])

        user.save()

        return JsonResponse(
            {"message": "User updated successfully"},
            status=200
        )

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def delete_user(request, user_id):
    if request.method == "DELETE":
        user = UserProfile.objects(id=user_id).first()

        if not user:
            return JsonResponse({"error": "User not found"}, status=404)

        user.delete()

        return JsonResponse({"message": "User deleted successfully"}, status=200)

    return JsonResponse({"error": "DELETE method required"}, status=400)


def get_user_by_id(request, user_id):
    if request.method == "GET":
        user = UserProfile.objects(id=user_id).first()

        if not user:
            return JsonResponse({"error": "User not found"}, status=404)

        data = {
            "id": str(user.id),
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone": user.phone,
            "department": user.department,
            "role": user.role,
            "join_date": user.join_date,
        }

        return JsonResponse(data, status=200)
 
    return JsonResponse({"error": "GET method required"}, status=400)


def get_all_users(request):
    if request.method == "GET":
        users = UserProfile.objects()

        data = []
        for user in users:
            data.append({
                "id": str(user.id),
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone": user.phone,
                "department": user.department,
                "role": user.role,
                "join_date": user.join_date,
            })

        return JsonResponse({"users": data}, status=200)

    return JsonResponse({"error": "GET method required"}, status=400)

def get_my_profile(request):
    user = UserProfile.objects(id=request.user_id).first()

    if not user:
        return JsonResponse({"error": "User not found"}, status=404)

    return JsonResponse({
        "username": user.username,
        "email": user.email,
        "role": user.role
    })

# ==============================================================================
#                             EMPLOYEE MANAGEMENT
# ==============================================================================

@csrf_exempt
def create_employee(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            # Basic required fields
            required_fields = ['first_name', 'last_name', 'email']
            if not all(field in data for field in required_fields):
                 return JsonResponse({"error": "Missing required fields: first_name, last_name, email"}, status=400)

            # Check duplicate email
            if Employee.objects(email=data['email']).first():
                return JsonResponse({"error": "Employee with this email already exists"}, status=400)

            # Date parsing for date_of_joining
            date_of_joining = None
            if data.get('date_of_joining'):
                try:
                    date_of_joining = datetime.strptime(data['date_of_joining'], "%Y-%m-%d")
                except ValueError:
                     return JsonResponse({"error": "Invalid date format for date_of_joining. Use YYYY-MM-DD"}, status=400)

            employee = Employee(
                first_name=data['first_name'],
                last_name=data['last_name'],
                email=data['email'],
                phone=data.get('phone', ''),
                position=data.get('position', ''),
                department=data.get('department', ''),
                date_of_joining=date_of_joining
            )
            employee.save()
            return JsonResponse({"message": "Employee created successfully", "id": str(employee.id)}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "POST method required"}, status=400)

@csrf_exempt
def update_employee(request, employee_id):
    if request.method != "PUT":
        return JsonResponse({"error": "PUT method required"}, status=405)
    try:
        data = json.loads(request.body)
        employee = Employee.objects(id=employee_id).first()
        if not employee:
            return JsonResponse({"error": "Employee not found"}, status=404)
        
        employee.first_name = data.get('first_name', employee.first_name)
        employee.last_name = data.get('last_name', employee.last_name)
        employee.email = data.get('email', employee.email)
        employee.phone = data.get('phone', employee.phone)
        employee.position = data.get('position', employee.position)
        employee.department = data.get('department', employee.department)
        
        if data.get('date_of_joining'):
             try:
                employee.date_of_joining = datetime.strptime(data['date_of_joining'], "%Y-%m-%d")
             except ValueError:
                 return JsonResponse({"error": "Invalid date format for date_of_joining. Use YYYY-MM-DD"}, status=400)
        
        employee.updated_at = datetime.utcnow()
        employee.save()
        return JsonResponse({"message": "Employee updated successfully"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def delete_employee(request, employee_id):
    if request.method != "DELETE":
         return JsonResponse({"error": "DELETE method required"}, status=405)
    try:
        employee = Employee.objects(id=employee_id).first()
        if not employee:
             return JsonResponse({"error": "Employee not found"}, status=404)
        employee.delete()
        return JsonResponse({"message": "Employee deleted successfully"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

def get_all_employees(request):
    if request.method != "GET":
         return JsonResponse({"error": "GET method required"}, status=405)
    try:
        employees = Employee.objects()
        data = []
        for emp in employees:
            data.append({
                "id": str(emp.id),
                "first_name": emp.first_name,
                "last_name": emp.last_name,
                "email": emp.email,
                "phone": emp.phone,
                "position": emp.position,
                "department": emp.department,
                "date_of_joining": emp.date_of_joining,
                "created_at": emp.created_at
            })
        return JsonResponse({"employees": data}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

# ==============================================================================
#                                HR MANAGEMENT
# ==============================================================================

@csrf_exempt
def create_hr(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            required_fields = ['first_name', 'last_name', 'email']
            if not all(field in data for field in required_fields):
                 return JsonResponse({"error": "Missing required fields: first_name, last_name, email"}, status=400)

            if HR.objects(email=data['email']).first():
                return JsonResponse({"error": "HR with this email already exists"}, status=400)

            hr = HR(
                first_name=data['first_name'],
                last_name=data['last_name'],
                email=data['email'],
                phone=data.get('phone', ''),
                position=data.get('position', ''),
                department=data.get('department', '')
            )
            hr.save()
            return JsonResponse({"message": "HR created successfully", "id": str(hr.id)}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "POST method required"}, status=400)

@csrf_exempt
def update_hr(request, hr_id):
    if request.method != "PUT":
        return JsonResponse({"error": "PUT method required"}, status=405)
    try:
        data = json.loads(request.body)
        hr = HR.objects(id=hr_id).first()
        if not hr:
            return JsonResponse({"error": "HR not found"}, status=404)
        
        hr.first_name = data.get('first_name', hr.first_name)
        hr.last_name = data.get('last_name', hr.last_name)
        hr.email = data.get('email', hr.email)
        hr.phone = data.get('phone', hr.phone)
        hr.position = data.get('position', hr.position)
        hr.department = data.get('department', hr.department)
        
        hr.updated_at = datetime.utcnow()
        hr.save()
        return JsonResponse({"message": "HR updated successfully"}, status=200)
    except Exception as e:
         return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def delete_hr(request, hr_id):
    if request.method != "DELETE":
         return JsonResponse({"error": "DELETE method required"}, status=405)
    try:
        hr = HR.objects(id=hr_id).first()
        if not hr:
             return JsonResponse({"error": "HR not found"}, status=404)
        hr.delete()
        return JsonResponse({"message": "HR deleted successfully"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

def get_all_hrs(request):
    if request.method != "GET":
         return JsonResponse({"error": "GET method required"}, status=405)
    try:
        hrs = HR.objects()
        data = []
        for hr in hrs:
            data.append({
                "id": str(hr.id),
                "first_name": hr.first_name,
                "last_name": hr.last_name,
                "email": hr.email,
                "phone": hr.phone,
                "position": hr.position,
                "department": hr.department,
                "created_at": hr.created_at
            })
        return JsonResponse({"hr_records": data}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ==============================================================================
#                             EMPLOYEE DOCUMENTS
# ==============================================================================

@csrf_exempt
def upload_employee_document(request, employee_id):
    if request.method != 'POST':
        return JsonResponse({"error": "POST method required"}, status=405)

    try:
        file = None
        file_name = None
        category = "OTHER"
        alert_status = "Active"

        if request.content_type == 'application/json':
            data = json.loads(request.body)
            
            # Case A: Base64 Upload
            if 'file_data' in data and 'file_name' in data:
                try:
                    format, imgstr = data['file_data'].split(';base64,') if ';base64,' in data['file_data'] else (None, data['file_data'])
                    decoded_file = base64.b64decode(imgstr)
                    file_name = data['file_name']
                    file = ContentFile(decoded_file, name=file_name)
                    category = data.get('category', 'OTHER')
                    alert_status = data.get('alert_status', 'Active')
                except Exception as e:
                    return JsonResponse({"error": f"Invalid base64 data: {str(e)}"}, status=400)
            
            # Case B: URL Upload
            elif 'file_url' in data:
                try:
                    resp = requests.get(data['file_url'], timeout=10)
                    resp.raise_for_status()
                    file_name = data.get('file_name') or os.path.basename(data['file_url'].split("?")[0])
                    if not file_name:
                        file_name = f"downloaded_file_{uuid.uuid4().hex[:8]}"
                    file = ContentFile(resp.content, name=file_name)
                    category = data.get('category', 'OTHER')
                    alert_status = data.get('alert_status', 'Active')
                except Exception as e:
                    return JsonResponse({"error": f"Failed to download file from URL: {str(e)}"}, status=400)
            
            else:
                return JsonResponse({"error": "JSON upload requires either ('file_data' and 'file_name') or 'file_url'"}, status=400)
        else:
            if not request.FILES.get('file'):
                return JsonResponse({"error": "No file provided"}, status=400)
            file = request.FILES['file']
            file_name = file.name
            category = request.POST.get('category', 'OTHER')
            alert_status = request.POST.get('alert_status', 'Active')

        # Validation
        valid_extensions = [
            '.pdf', '.png', '.jpg', '.jpeg', '.csv', 
            '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', 
            '.txt', '.zip', '.rar', '.7z'
        ]
        ext = os.path.splitext(file_name)[1].lower()
        if ext not in valid_extensions:
            return JsonResponse({
                "error": f"Invalid file type. Allowed: {', '.join(valid_extensions)}"
            }, status=400)

        if file.size > 5 * 1024 * 1024:  # 5MB limit
            return JsonResponse({"error": "File size exceeds 5MB limit"}, status=400)

        # Confirm employee exists - Check in Employee collection now, not UserProfile
        if not Employee.objects(id=employee_id).first():
             return JsonResponse({"error": "Employee not found in 'employee' collection"}, status=404)

        # Save file
        fs = FileSystemStorage()
        # Generate unique filename
        filename = f"{uuid.uuid4()}{ext}"
        saved_path = fs.save(os.path.join('documents', filename), file)
        file_url = fs.url(saved_path)

        # Date handling as requested: issue_date is now, expiry_date is 7 days from now
        now = datetime.utcnow()
        auto_issue_date = now
        auto_expiry_date = now + timedelta(days=7)

        # Create record
        doc = EmployeeDocument(
            employee_id=str(employee_id),
            file_path=file_url,
            file_name=file_name,
            file_type=ext.replace('.', '').upper(),
            document_category=category,
            issue_date=auto_issue_date,
            expiry_date=auto_expiry_date,
            alert_status=alert_status
        )
        doc.save()

        return JsonResponse({
            "message": "File uploaded successfully",
            "document": {
                "id": str(doc.id),
                "url": file_url,
                "name": doc.file_name,
                "type": doc.file_type
            }
        }, status=201)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


def get_employee_documents(request, employee_id):
    if request.method != 'GET':
        return JsonResponse({"error": "GET method required"}, status=405)

    try:
        docs = EmployeeDocument.objects(employee_id=employee_id)
        data = []
        for doc in docs:
            data.append({
                "id": str(doc.id),
                "url": doc.file_path,
                "name": doc.file_name,
                "type": doc.file_type,
                "upload_date": doc.upload_date
            })
        
        return JsonResponse({"documents": data}, status=200)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def generate_offer_letter(request, employee_id):
    if request.method != "POST":
        return JsonResponse({"error": "POST method required"}, status=405)

    try:
        # Fetch from Employee collection
        employee = Employee.objects(id=employee_id).first()
        if not employee:
            return JsonResponse({"error": "Employee not found"}, status=404)

        context = {
            "employee_name": f"{employee.first_name} {employee.last_name}",
            "employee_address": employee.address if employee.address else "N/A",
            "position": employee.position,
            "department": employee.department,
            "joining_date": employee.date_of_joining.strftime("%B %d, %Y") if employee.date_of_joining else "N/A",
            "date": datetime.now().strftime("%B %d, %Y"),
        }

        pdf_content = render_to_pdf("documents/offer_letter.html", context)
        if not pdf_content:
            return JsonResponse({"error": "Failed to generate PDF"}, status=500)

        filename = f"OfferLetter_{employee.first_name}_{uuid.uuid4().hex[:6]}.pdf"
        file_url = save_pdf(pdf_content, filename)

        # Save record
        doc = EmployeeDocument(
            employee_id=str(employee.id),
            file_path=file_url,
            file_name=filename,
            file_type="PDF",
            document_category="Offer Letter",
            issue_date=datetime.now()
        )
        doc.save()

        return JsonResponse({
            "message": "Offer letter generated successfully",
            "document": {
                "id": str(doc.id),
                "url": file_url,
                "name": doc.file_name
            }
        }, status=201)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


def get_document_by_id(request, document_id):
    if request.method != "GET":
        return JsonResponse({"error": "GET method required"}, status=405)

    try:
        doc = EmployeeDocument.objects(id=document_id).first()
        if not doc:
            return JsonResponse({"error": "Document not found"}, status=404)

        return JsonResponse({
            "id": str(doc.id),
            "employee_id": doc.employee_id,
            "url": doc.file_path,
            "name": doc.file_name,
            "type": doc.file_type,
            "category": doc.document_category,
            "issue_date": doc.issue_date,
            "expiry_date": doc.expiry_date,
            "alert_status": doc.alert_status,
            "upload_date": doc.upload_date
        }, status=200)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

# ==============================================================================
#                             HR DOCUMENTS
# ==============================================================================

@csrf_exempt
def upload_hr_document(request, hr_id):
    if request.method != 'POST':
        return JsonResponse({"error": "POST method required"}, status=405)
    try:
        file = None
        file_name = None
        category = "OTHER"
        alert_status = "Active"

        if request.content_type == 'application/json':
            data = json.loads(request.body)
            
            # Case A: Base64 Upload
            if 'file_data' in data and 'file_name' in data:
                try:
                    format, imgstr = data['file_data'].split(';base64,') if ';base64,' in data['file_data'] else (None, data['file_data'])
                    decoded_file = base64.b64decode(imgstr)
                    file_name = data['file_name']
                    file = ContentFile(decoded_file, name=file_name)
                    category = data.get('category', 'OTHER')
                    alert_status = data.get('alert_status', 'Active')
                except Exception as e:
                    return JsonResponse({"error": f"Invalid base64 data: {str(e)}"}, status=400)
            
            # Case B: URL Upload
            elif 'file_url' in data:
                try:
                    resp = requests.get(data['file_url'], timeout=10)
                    resp.raise_for_status()
                    file_name = data.get('file_name') or os.path.basename(data['file_url'].split("?")[0])
                    if not file_name:
                        file_name = f"downloaded_hr_file_{uuid.uuid4().hex[:8]}"
                    file = ContentFile(resp.content, name=file_name)
                    category = data.get('category', 'OTHER')
                    alert_status = data.get('alert_status', 'Active')
                except Exception as e:
                    return JsonResponse({"error": f"Failed to download file from URL: {str(e)}"}, status=400)
            
            else:
                return JsonResponse({"error": "JSON upload requires either ('file_data' and 'file_name') or 'file_url'"}, status=400)
        else:
            if not request.FILES.get('file'):
                return JsonResponse({"error": "No file provided"}, status=400)
            file = request.FILES['file']
            file_name = file.name
            category = request.POST.get('category', 'OTHER')
            alert_status = request.POST.get('alert_status', 'Active')

        # Validation
        valid_extensions = [
            '.pdf', '.png', '.jpg', '.jpeg', '.csv', 
            '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', 
            '.txt', '.zip', '.rar', '.7z'
        ]
        ext = os.path.splitext(file_name)[1].lower()
        if ext not in valid_extensions:
            return JsonResponse({
                "error": f"Invalid file type. Allowed: {', '.join(valid_extensions)}"
            }, status=400)

        # Confirm HR exists
        if not HR.objects(id=hr_id).first():
             return JsonResponse({"error": "HR not found"}, status=404)

        fs = FileSystemStorage()
        filename = f"{uuid.uuid4()}{ext}"
        saved_path = fs.save(os.path.join('hr_documents', filename), file)
        file_url = fs.url(saved_path)

        # Date handling as requested: issue_date is now, expiry_date is 7 days from now
        now = datetime.utcnow()
        auto_issue_date = now
        auto_expiry_date = now + timedelta(days=7)

        doc = HRDocument(
            hr_id=str(hr_id),
            file_path=file_url,
            file_name=file_name,
            file_type=ext.replace('.', '').upper(),
            document_category=category,
            issue_date=auto_issue_date,
            expiry_date=auto_expiry_date,
            alert_status=alert_status
        )
        doc.save()

        return JsonResponse({
            "message": "HR File uploaded successfully",
            "document": {
                "id": str(doc.id),
                "url": file_url,
                "name": doc.file_name,
                "type": doc.file_type
            }
        }, status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

def get_hr_documents(request, hr_id):
    if request.method != 'GET':
        return JsonResponse({"error": "GET method required"}, status=405)
    try:
        docs = HRDocument.objects(hr_id=hr_id)
        data = []
        for doc in docs:
            data.append({
                "id": str(doc.id),
                "url": doc.file_path,
                "name": doc.file_name,
                "type": doc.file_type,
                "upload_date": doc.upload_date
            })
        return JsonResponse({"documents": data}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

# ==============================================================================
#                                ANALYTICS
# ==============================================================================

def get_expiry_alerts(request):
    """
    Returns documents that are expired or expiring soon (within 30 days).
    Checks both EmployeeDocument and HRDocument collections.
    """
    if request.method != "GET":
        return JsonResponse({"error": "GET method required"}, status=405)

    try:
        now = datetime.now()
        alerts = []

        # 1. Check Employee Documents
        emp_docs = EmployeeDocument.objects(expiry_date__exists=True, expiry_date__ne=None)
        
        for doc in emp_docs:
            status = "Active"
            if doc.expiry_date < now:
                status = "Expired"
            elif (doc.expiry_date - now).days <= 30:
                status = "Expiring Soon"
            
            if status != "Active":
                alerts.append({
                    "type": "Employee",
                    "document_id": str(doc.id),
                    "owner_id": doc.employee_id,
                    "name": doc.file_name,
                    "category": doc.document_category,
                    "expiry_date": doc.expiry_date,
                    "status": status
                })

        # 2. Check HR Documents
        hr_docs = HRDocument.objects(expiry_date__exists=True, expiry_date__ne=None)
        
        for doc in hr_docs:
            status = "Active"
            if doc.expiry_date < now:
                status = "Expired"
            elif (doc.expiry_date - now).days <= 30:
                status = "Expiring Soon"
            
            if status != "Active":
                alerts.append({
                    "type": "HR",
                    "document_id": str(doc.id),
                    "owner_id": doc.hr_id,
                    "name": doc.file_name,
                    "category": doc.document_category,
                    "expiry_date": doc.expiry_date,
                    "status": status
                })

        return JsonResponse({"alerts": alerts}, status=200)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
