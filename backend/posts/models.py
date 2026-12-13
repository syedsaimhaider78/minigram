from django.db import models

class Post(models.Model):
    caption = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.caption