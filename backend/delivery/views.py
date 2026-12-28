import secrets
from datetime import timedelta
from django.contrib.auth.hashers import make_password,check_password
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from accounts.permissions import require,role
from orders.models import Order
from .models import Delivery
def job_data(job):
    o=job.order
    return {'id':job.id,'order':o.id,'shop':o.shop.name,'pickup':o.shop.address,'dropoff':o.dropoff,'customer':o.student.first_name,'runner':job.runner.first_name,'status':job.status,'fee':o.delivery_fee}
@api_view(['GET','POST'])
def jobs(request):
    require(request.user,'admin','runner')
    if request.method=='GET':
        qs=Delivery.objects.select_related('order__shop','order__student','runner')
        if role(request.user)=='runner': qs=qs.filter(runner=request.user)
        return Response([job_data(j) for j in qs])
    require(request.user,'admin')
    with transaction.atomic():
        o=get_object_or_404(Order.objects.select_for_update(),pk=request.data.get('order'),status='ready',delivery_method='campus')
        runner=get_object_or_404(get_user_model(),pk=request.data.get('runner'),profile__role='runner',profile__approved=True,is_active=True)
        if Delivery.objects.filter(order=o).exists(): raise ValidationError('Order already assigned.')
        j=Delivery.objects.create(order=o,runner=runner)
    return Response(job_data(j),status=201)
@api_view(['POST'])
def advance(request,pk):
    require(request.user,'runner')
    with transaction.atomic():
        j=get_object_or_404(Delivery.objects.select_for_update(),pk=pk,runner=request.user)
        target=request.data.get('status')
        if {'assigned':'accepted','accepted':'picked_up','picked_up':'in_transit'}.get(j.status)!=target: raise ValidationError('Invalid delivery transition.')
        o=Order.objects.select_for_update().get(pk=j.order_id)
        if o.status not in ('ready','in_transit'): raise ValidationError('Order not ready.')
        j.status=target;j.save(update_fields=['status'])
        if target=='in_transit': o.status='in_transit';o.save(update_fields=['status','updated_at'])
    return Response(job_data(j))
@api_view(['POST'])
def issue_otp(request,pk):
    require(request.user,'student')
    with transaction.atomic():
        j=get_object_or_404(Delivery.objects.select_for_update(),order_id=pk,order__student=request.user,status='in_transit')
        if j.otp_expires and j.otp_expires>timezone.now() and j.attempts<5: raise ValidationError('An active code already exists. Wait until it expires before generating another.')
        code=str(secrets.randbelow(1000000)).zfill(6)
        j.otp_hash=make_password(code);j.otp_expires=timezone.now()+timedelta(minutes=10);j.attempts=0;j.save()
    return Response({'code':code,'expires_in_seconds':600})
@api_view(['POST'])
def verify(request,pk):
    require(request.user,'runner')
    with transaction.atomic():
        j=get_object_or_404(Delivery.objects.select_for_update(),pk=pk,runner=request.user,status='in_transit')
        if not j.otp_expires or j.otp_expires<=timezone.now() or j.attempts>=5: raise ValidationError('Code expired or locked.')
        if not check_password(str(request.data.get('code','')),j.otp_hash):
            j.attempts+=1;j.save(update_fields=['attempts'])
            return Response({'detail':'Incorrect code.'},status=400)
        o=Order.objects.select_for_update().get(pk=j.order_id)
        if o.payment.status!='paid': raise ValidationError('Record cash collection first.')
        j.status='delivered';j.delivered_at=timezone.now();j.otp_hash='';j.save()
        o.status='delivered';o.save(update_fields=['status','updated_at'])
    return Response(job_data(j))
