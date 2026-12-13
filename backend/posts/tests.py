from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from .models import Comment, Like, Post

User = get_user_model()


class PostModelTests(TestCase):
    def test_duplicate_like_fails(self):
        user = User.objects.create_user(username='alice', password='StrongPassword123!')
        post = Post.objects.create(author=user, image='posts/sample.jpg', caption='Hello')
        Like.objects.create(user=user, post=post)

        with self.assertRaises(IntegrityError):
            Like.objects.create(user=user, post=post)

    def test_post_and_comment_ordering(self):
        user = User.objects.create_user(username='alice', password='StrongPassword123!')
        first_post = Post.objects.create(author=user, image='posts/1.jpg', caption='First')
        second_post = Post.objects.create(author=user, image='posts/2.jpg', caption='Second')

        self.assertEqual(list(user.posts.all()), [second_post, first_post])

        first_comment = Comment.objects.create(user=user, post=first_post, text='First comment')
        second_comment = Comment.objects.create(user=user, post=first_post, text='Second comment')

        self.assertEqual(list(first_post.comments.all()), [first_comment, second_comment])

    def test_deleting_user_cascades_posts_likes_and_comments(self):
        alice = User.objects.create_user(username='alice', password='StrongPassword123!')
        bob = User.objects.create_user(username='bob', password='StrongPassword123!')

        alice_post = Post.objects.create(author=alice, image='posts/alice.jpg', caption='Alice post')
        bob_post = Post.objects.create(author=bob, image='posts/bob.jpg', caption='Bob post')

        # Alice likes and comments on Bob's post; Bob likes and comments on Alice's post.
        Like.objects.create(user=alice, post=bob_post)
        Like.objects.create(user=bob, post=alice_post)
        Comment.objects.create(user=alice, post=bob_post, text='Nice!')
        Comment.objects.create(user=bob, post=alice_post, text='Great!')

        alice_id = alice.id
        alice.delete()

        # Alice's post (and Bob's like/comment on it) and Alice's like/comment on Bob's post are deleted.
        self.assertEqual(Post.objects.filter(author_id=alice_id).count(), 0)
        self.assertEqual(Post.objects.filter(author=bob).count(), 1)
        self.assertEqual(Like.objects.count(), 0)
        self.assertEqual(Comment.objects.count(), 0)

    def test_post_caption_max_length_validation(self):
        user = User.objects.create_user(username='alice', password='StrongPassword123!')

        valid_post = Post(author=user, image='posts/sample.jpg', caption='a' * 2200)
        valid_post.full_clean()

        invalid_post = Post(author=user, image='posts/sample.jpg', caption='a' * 2201)
        with self.assertRaises(ValidationError) as ctx:
            invalid_post.full_clean()
        self.assertIn('caption', ctx.exception.message_dict)
