from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .field_review import prepare_review,load_review,review_payload,rebase_review
from .field_validation import validate_review
from ..serializers_field import ReviewInput,ValidationInput


class FieldReviewCreateView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request,enterprise_id):
        serializer=ReviewInput(data=request.data); serializer.is_valid(raise_exception=True)
        return Response(prepare_review(enterprise_id,request.user,**serializer.validated_data),status=201)


class FieldReviewDetailView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request,review_id):
        return Response(review_payload(load_review(review_id,request.user),request.user),headers={'Cache-Control':'private, no-store'})


class FieldReviewValidationView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request,review_id):
        serializer=ValidationInput(data=request.data); serializer.is_valid(raise_exception=True)
        return Response(validate_review(review_id,request.user,**serializer.validated_data))


class FieldReviewRebaseView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request,review_id):
        serializer=ValidationInput(data=request.data); serializer.is_valid(raise_exception=True)
        data=serializer.validated_data
        return Response(rebase_review(review_id,request.user,revision=data['revision'],proposed=data['proposed']))
