from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.models import RoleChoices, User
from apps.accounts.permissions import IsOrgAdmin
from apps.accounts.serializers import (
    CreateMemberSerializer,
    LoginSerializer,
    RegisterOrgSerializer,
    UpdateMemberSerializer,
    UserProfileSerializer,
)
from apps.audit.services import record_audit_event
from apps.ledger.services.coa_seed import seed_standard_coa


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "anon_auth"

    @transaction.atomic
    def post(self, request):
        serializer = RegisterOrgSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org, user = serializer.create_org_and_admin()
        seed_standard_coa(org)
        record_audit_event(
            organization=org,
            actor=user,
            action="ORG_REGISTERED",
            entity_type="Organization",
            entity_id=org.id,
            summary=f"Organization '{org.name}' registered by {user.email}",
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "anon_auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = User.objects.select_related("organization").get(pk=request.user.pk)
        return Response(UserProfileSerializer(user).data)


class MemberListCreateView(APIView):
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        members = (
            User.objects.select_related("organization")
            .filter(organization_id=request.user.organization_id)
            .order_by("email")
        )
        return Response(UserProfileSerializer(members, many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = CreateMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        member = User.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password"],
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            organization=request.user.organization,
            role=data["role"],
        )
        record_audit_event(
            organization=request.user.organization,
            actor=request.user,
            action="MEMBER_ADDED",
            entity_type="User",
            entity_id=member.id,
            summary=f"Added {member.email} as {member.role}",
            metadata={"role": member.role},
        )
        return Response(UserProfileSerializer(member).data, status=status.HTTP_201_CREATED)


class MemberDetailView(APIView):
    permission_classes = [IsOrgAdmin]

    @transaction.atomic
    def patch(self, request, pk):
        member = get_object_or_404(
            User, pk=pk, organization_id=request.user.organization_id
        )
        serializer = UpdateMemberSerializer(member, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        new_role = serializer.validated_data.get("role", member.role)
        new_active = serializer.validated_data.get("is_active", member.is_active)

        if member.role == RoleChoices.ADMIN and (
            new_role != RoleChoices.ADMIN or not new_active
        ):
            other_admins = User.objects.filter(
                organization_id=request.user.organization_id,
                role=RoleChoices.ADMIN,
                is_active=True,
            ).exclude(pk=member.pk)
            if not other_admins.exists():
                return Response(
                    {"detail": "Organization must retain at least one active Admin."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        old_role = member.role
        serializer.save()
        record_audit_event(
            organization=request.user.organization,
            actor=request.user,
            action="ROLE_CHANGED",
            entity_type="User",
            entity_id=member.id,
            summary=f"Updated {member.email}: role {old_role} -> {member.role}, active={member.is_active}",
            metadata={"old_role": old_role, "new_role": member.role, "is_active": member.is_active},
        )
        return Response(UserProfileSerializer(member).data)
