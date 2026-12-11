from django.db.models import Count, Q
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser, IsAuthenticatedOrReadOnly

from blog.models import Comment, Post, Tag

from .permissions import IsAuthorOrReadOnly
from .serializers import CommentSerializer, PostSerializer, TagSerializer


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]

    def get_queryset(self):
        qs = Post.objects.select_related("author").prefetch_related("tags")
        user = self.request.user
        if user.is_authenticated:
            qs = qs.filter(Q(is_published=True) | Q(author=user))
        else:
            qs = qs.filter(is_published=True)
        return qs.annotate(comments_count=Count("comments", distinct=True)).order_by(
            "-created_at", "-pk"
        )

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]

    def get_queryset(self):
        qs = Comment.objects.select_related("author", "post").filter(post__is_published=True)
        post_id = self.request.query_params.get("post")
        if post_id:
            qs = qs.filter(post_id=post_id)
        return qs

    def perform_create(self, serializer):
        post = serializer.validated_data["post"]
        if not post.is_published:
            raise PermissionDenied("Нельзя комментировать неопубликованную статью.")
        serializer.save(author=self.request.user)


class TagViewSet(viewsets.ModelViewSet):
    """Читать теги могут все, создавать и менять — только администратор."""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return []
        return [IsAdminUser()]
