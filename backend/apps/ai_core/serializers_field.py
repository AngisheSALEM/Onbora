from rest_framework import serializers


class ReviewInput(serializers.Serializer):
    source_system=serializers.ChoiceField(choices=['manual','conversation','extraction','post_call'],default='manual')
    text=serializers.CharField(max_length=30000,trim_whitespace=False)
    external_id=serializers.CharField(max_length=160,required=False)
    occurred_at=serializers.DateTimeField(required=False)


class ValidationInput(serializers.Serializer):
    revision=serializers.IntegerField(min_value=1)
    expected_version=serializers.IntegerField(min_value=1)
    proposed=serializers.ListField(child=serializers.DictField(),max_length=30)
    reviewed_events=serializers.ListField(child=serializers.DictField(),max_length=30,default=list)
    authorize_exchange=serializers.BooleanField(default=False)
    decision=serializers.ChoiceField(choices=['approve','reject'],default='approve')
