from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .models import Post, Follow, Like, Comment
from .forms import RegisterForm, ProfileForm, PostForm, CommentForm

def register(request):
    if request.user.is_authenticated:
        return redirect('feed')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('feed')
    return render(request, 'registration/register.html', {'form': form})

@login_required
def feed(request):
    followed_ids = Follow.objects.filter(follower=request.user).values_list('followed_id', flat=True)
    posts = Post.objects.filter(Q(author__in=followed_ids) | Q(author=request.user)).select_related('author').order_by('-created_at')
    return render(request, 'social/feed.html', {'posts': posts})

@login_required
def profile(request, username):
    from django.contrib.auth.models import User
    user = get_object_or_404(User, username=username)
    posts = user.posts.all().order_by('-created_at')
    is_following = Follow.objects.filter(follower=request.user, followed=user).exists()
    context = {'profile_user': user, 'posts': posts, 'is_following': is_following,
               'posts_count': posts.count(), 'followers_count': user.follower_links.count(),
               'following_count': user.following_links.count()}
    return render(request, 'social/profile.html', context)

@login_required
def search(request):
    query = request.GET.get('q', '').strip()
    from django.contrib.auth.models import User
    users = User.objects.filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(first_name__icontains=query)).exclude(pk=request.user.pk) if query else User.objects.none()
    return render(request, 'social/search.html', {'query': query, 'users': users})

@login_required
def post_detail(request, pk):
    post = get_object_or_404(Post.objects.select_related('author'), pk=pk)
    form = CommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('post_detail', pk=pk)
    return render(request, 'social/post_detail.html', {'post': post, 'form': form, 'liked': post.likes.filter(user=request.user).exists()})

@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('post_detail', pk=post.pk)
    return render(request, 'social/post_form.html', {'form': form})

@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user.profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('profile', username=request.user.username)
    return render(request, 'social/profile_form.html', {'form': form})

@login_required
def follow_toggle(request, username):
    from django.contrib.auth.models import User
    target = get_object_or_404(User, username=username)
    if target != request.user and request.method == 'POST':
        relation, created = Follow.objects.get_or_create(follower=request.user, followed=target)
        if not created:
            relation.delete()
    return redirect('profile', username=username)

@login_required
def like_toggle(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == 'POST':
        like, created = Like.objects.get_or_create(post=post, user=request.user)
        if not created:
            like.delete()
    return redirect('post_detail', pk=pk)
