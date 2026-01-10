from django.contrib import admin


class DeletedAtFilter(admin.SimpleListFilter):
    title = 'Deleted'
    parameter_name = 'deleted'

    def lookups(self, request, model_admin):
        return (
            ('deleted', 'Deleted'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'deleted':
            queryset = queryset.model.objects_no_deleted.all()
            return queryset
        return queryset


def custom_delete_action(modeladmin, request, queryset):
    for obj in queryset:
        obj.deleted()
    modeladmin.message_user(request, "Selected items have been deleted.")


custom_delete_action.short_description = "Delete selected"


class CustomModelAdmin(admin.ModelAdmin):
    exclude = ('deleted_at',)

    def get_list_filter(self, request):
        list_filter = tuple(self.list_filter)
        list_filter += (DeletedAtFilter,)
        return list_filter

    def has_delete_permission(self, request, obj=None):
        return False

    actions = (custom_delete_action,)

    def get_actions(self, request):
        if request.GET.get('deleted'):
            actions = {}
            return actions
        return super(CustomModelAdmin, self).get_actions(request)

    def delete_model(self, request, obj):
        obj.deleted()
