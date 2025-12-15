
from django.contrib import admin
from django.urls import path
from myproject import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('',views.home),
    path('/',views.home),
    path('img_stg.html/',views.img_stg,name="encryption"),
    path('reverse_img_stg.html/',views.reverse_img_stg,name="decryption"),
    path('img_enc.html/',views.img_enc,name="hide_img"),
    path('img_dec.html/',views.img_dec,name="show_img"),
    path('rough.html/',views.rough,name="rough"),

]
