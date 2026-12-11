from django.contrib import admin

from .models import Comment, Post, Tag


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "is_published", "created_at"]
    list_filter = ["is_published", "created_at", "tags", "author"]
    search_fields = ["title", "body", "author__username"]
    list_select_related = ["author"]
    filter_horizontal = ["tags"]
    date_hierarchy = "created_at"
    inlines = [CommentInline]


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["short_body", "author", "post", "created_at"]
    list_filter = ["created_at", "author"]
    search_fields = ["body", "author__username", "post__title"]
    list_select_related = ["author", "post"]

    @admin.display(description="Комментарий")
    def short_body(self, obj):
        return obj.body[:50]
