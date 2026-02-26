"""
Instagram Service — Coleta de Perfil via Instaloader
Mais caprichoso anti-bot — serviço opcional.
"""

import os


class InstagramService:
    def __init__(self):
        self._loader = None

    def _get_loader(self):
        """Lazy-load instaloader."""
        if self._loader is None:
            try:
                import instaloader
                self._loader = instaloader.Instaloader(
                    download_pictures=False,
                    download_videos=False,
                    download_video_thumbnails=False,
                    download_geotags=False,
                    download_comments=False,
                    save_metadata=False,
                    compress_json=False
                )
            except ImportError:
                print("[InstagramService] instaloader not installed. Run: pip install instaloader")
                return None
        return self._loader

    def collect_profile(self, instagram_handle: str, person_id: str = None, max_posts: int = 20) -> dict:
        """
        Collect Instagram profile bio and post captions.

        Args:
            instagram_handle: Instagram username (without @)
            person_id: Person ID for tracking
            max_posts: Maximum number of posts to collect captions from
        """
        loader = self._get_loader()
        if not loader:
            return {
                'error': 'instaloader not installed',
                'person_id': person_id,
                'source_type': 'instagram'
            }

        # Remove @ if present
        handle = instagram_handle.lstrip('@')

        try:
            import instaloader
            profile = instaloader.Profile.from_username(loader.context, handle)

            # Collect bio
            bio = profile.biography or ''
            full_name = profile.full_name or handle

            # Collect post captions
            captions = []
            post_count = 0
            for post in profile.get_posts():
                if post_count >= max_posts:
                    break
                if post.caption:
                    captions.append(post.caption)
                post_count += 1

            raw_text = f"BIO:\n{bio}\n\nPOSTS ({len(captions)} captions):\n"
            raw_text += '\n---\n'.join(captions)

            return {
                'person_id': person_id,
                'source_type': 'instagram',
                'source_url': f'https://instagram.com/{handle}',
                'title': f'Instagram - {full_name}',
                'author': full_name,
                'raw_text': raw_text,
                'metadata': {
                    'handle': handle,
                    'full_name': full_name,
                    'bio': bio,
                    'followers': profile.followers,
                    'following': profile.followees,
                    'post_count': profile.mediacount,
                    'captions_collected': len(captions),
                    'collected_via': 'instaloader'
                }
            }
        except Exception as e:
            return {
                'error': f'Instagram collection failed: {str(e)}',
                'person_id': person_id,
                'source_type': 'instagram'
            }
