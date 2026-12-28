from django.contrib.auth import get_user_model
from django.db.models import Sum,Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from accounts.permissions import require,role
from accounts.views import user_data
from accounts.models import Profile
from orders.views import visible
from payments.models import Payment
from shops.models import Shop
from .models import Announcement,Rule,Contact
class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta: model=Announcement;fields='__all__';read_only_fields=['id','created_at']
class ContactSerializer(serializers.ModelSerializer):
    class Meta: model=Contact;fields=['name','email','subject','message']
@api_view(['POST'])
@permission_classes([AllowAny])
def contact(request):
    s=ContactSerializer(data=request.data);s.is_valid(raise_exception=True);s.save();return Response({'ok':True},status=201)
@api_view(['GET','POST'])
def announcements(request):
    if request.method=='POST':
        require(request.user,'admin');s=AnnouncementSerializer(data=request.data);s.is_valid(raise_exception=True);s.save();return Response(s.data,status=201)
    qs=Announcement.objects.order_by('-created_at')
    if role(request.user)!='admin': qs=qs.filter(Q(audience='all')|Q(audience=role(request.user)))
    return Response(AnnouncementSerializer(qs,many=True).data)
@api_view(['DELETE','PATCH'])
def announcement(request,pk):
    require(request.user,'admin');a=get_object_or_404(Announcement,pk=pk)
    if request.method=='DELETE': a.delete();return Response(status=204)
    s=AnnouncementSerializer(a,data=request.data,partial=True);s.is_valid(raise_exception=True);s.save();return Response(s.data)
@api_view(['GET'])
def accounts(request):
    require(request.user,'admin')
    return Response([user_data(p.user) for p in Profile.objects.select_related('user').order_by('-id')])
@api_view(['PATCH'])
def approve(request,pk):
    require(request.user,'admin')
    p=get_object_or_404(Profile,user_id=pk)
    class Input(serializers.Serializer): approved=serializers.BooleanField()
    s=Input(data=request.data);s.is_valid(raise_exception=True);p.approved=s.validated_data['approved'];p.save(update_fields=['approved'])
    return Response(user_data(p.user))
@api_view(['GET','PATCH'])
def rules(request):
    require(request.user,'admin');r,_=Rule.objects.get_or_create(pk=1)
    if request.method=='PATCH':
        class Input(serializers.Serializer): delivery_fee=serializers.DecimalField(max_digits=8,decimal_places=2,min_value=0)
        s=Input(data=request.data);s.is_valid(raise_exception=True);r.delivery_fee=s.validated_data['delivery_fee'];r.save()
    return Response({'delivery_fee':r.delivery_fee})
@api_view(['GET'])
def stats(request):
    require(request.user,'student','shop','runner','admin')
    qs=visible(request.user)
    paid=Payment.objects.filter(order__in=qs,status='paid')
    res={'orders':qs.count(),'queued':qs.filter(status='queued').count(),'active':qs.filter(status__in=['accepted','printing','binding','ready','in_transit']).count(),'delivered':qs.filter(status='delivered').count(),'collected':paid.aggregate(total=Sum('amount'))['total'] or 0,'delivery_fees':qs.filter(status='delivered',delivery_method='campus').aggregate(total=Sum('delivery_fee'))['total'] or 0}
    if role(request.user)=='admin': res.update(users=Profile.objects.count(),shops=Shop.objects.count(),pending=Profile.objects.filter(approved=False).count())
    return Response(res)
