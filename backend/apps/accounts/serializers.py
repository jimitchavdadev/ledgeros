from django.contrib.auth import authenticate
from django.utils.text import slugify
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.models import Organization, RoleChoices, User


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "base_currency",
            "fiscal_year_start_month",
            "is_demo",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "is_demo", "created_at"]


class UserProfileSerializer(serializers.ModelSerializer):
    organization = OrganizationSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "organization",
        ]
        read_only_fields = ["id", "email", "organization"]


class RegisterOrgSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=80, required=False, default="")
    last_name = serializers.CharField(max_length=80, required=False, default="")
    organization_name = serializers.CharField(max_length=160)
    base_currency = serializers.CharField(max_length=3, default="USD")

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_base_currency(self, value: str) -> str:
        code = value.strip().upper()
        allowed = {"USD", "EUR", "GBP", "CAD", "AUD", "JPY", "CHF", "INR", "SGD", "NZD", "MXN", "BRL"}
        if code not in allowed:
            raise serializers.ValidationError(
                f"Unsupported currency '{code}'. Choose one of: {', '.join(sorted(allowed))}."
            )
        return code

    def create_org_and_admin(self):
        data = self.validated_data
        base_slug = slugify(data["organization_name"])[:60] or "org"
        slug = base_slug
        counter = 1
        while Organization.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        org = Organization.objects.create(
            name=data["organization_name"].strip(),
            slug=slug,
            base_currency=data["base_currency"].upper(),
        )
        user = User.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password"],
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            organization=org,
            role=RoleChoices.ADMIN,
        )
        return org, user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        user = authenticate(email=email, password=attrs["password"])
        if not user or not user.is_active:
            raise serializers.ValidationError("Invalid email or password.")
        refresh = RefreshToken.for_user(user)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": UserProfileSerializer(user).data,
        }


class CreateMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=80, required=False, default="")
    last_name = serializers.CharField(max_length=80, required=False, default="")
    role = serializers.ChoiceField(choices=RoleChoices.choices)

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized


class UpdateMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["role", "is_active"]
