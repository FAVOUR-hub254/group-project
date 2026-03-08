from django.shortcuts import render

# Create your views here.
def home(request):
    return render(request, 'home.html')
def about(request):
    return render(request,'about.html')
def spaces (request):
    return render(request,'spaces.html')
def rooms(request):
    return render(request,'rooms.html')
def location(request):
    return render(request,'location.html')
def contact(request):
    return render(request,'contact.html')
def account_preview(request):
    return render(request,'account_preview.html')
def after_reg (request):
    return render(request,'after_reg.html')
def book_a_bed (request):
    return render(request,'book_a_bed.html')
def sign_in (request):
    return render(request,'sign_in.html')



