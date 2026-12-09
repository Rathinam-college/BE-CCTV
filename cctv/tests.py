from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Biometric, Camera, NVR, NetworkSwitch

User = get_user_model()


class GlobalIPProtocolUniquenessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            email='superadmin@test.local',
            name='Test Admin',
            password='password123',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.cam = Camera.objects.create(
            cameraId='CAM-TEST-01',
            name='Gate Camera',
            siteName='A BLOCK - G',
            ipAddress='10.10.10.10',
            block='A BLOCK',
            floor='G',
        )

    def test_rejects_duplicate_ip_on_same_device_type(self):
        res = self.client.post('/cctv/api/cameras/', {
            'cameraId': 'CAM-TEST-02',
            'name': 'Lobby Camera',
            'siteName': 'A BLOCK - 1',
            'ipAddress': '10.10.10.10',
        }, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('ipAddress', res.data)
        self.assertIn('Duplicate IP Protocol', str(res.data['ipAddress']))

    def test_rejects_duplicate_ip_across_different_device_types(self):
        for endpoint, payload in [
            ('/cctv/api/cameras/nvrs/', {
                'nvrName': 'Test NVR',
                'location': 'Server Room',
                'ipAddress': '10.10.10.10',
            }),
            ('/cctv/api/cameras/biometrics/', {
                'name': 'Test Bio',
                'location': 'Main Gate',
                'ipAddress': ' 10.10.10.10 ',
            }),
            ('/cctv/api/cameras/switches/', {
                'name': 'Test Switch',
                'location': 'Rack 1',
                'ipAddress': '10.10.10.10',
            }),
        ]:
            res = self.client.post(endpoint, payload, format='json')
            self.assertEqual(res.status_code, 400, msg=f'Expected 400 for {endpoint}')
            self.assertIn('Duplicate IP Protocol', str(res.data['ipAddress']))

    def test_rejects_changing_ip_to_existing_ip_on_update(self):
        nvr = NVR.objects.create(
            nvrName='Main NVR',
            location='IT Room',
            ipAddress='10.10.10.20',
        )
        res = self.client.patch(f'/cctv/api/cameras/nvrs/{nvr.id}/', {
            'ipAddress': '10.10.10.10',
        }, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('Duplicate IP Protocol', str(res.data['ipAddress']))

    def test_allows_keeping_own_ip_or_unrelated_edits_on_legacy_duplicate(self):
        legacy_bio = Biometric.objects.create(
            name='Legacy Bio',
            location='Gate',
            ipAddress='10.10.10.10',
        )
        res = self.client.put(f'/cctv/api/cameras/biometrics/{legacy_bio.id}/', {
            'name': 'Legacy Bio Renamed',
            'location': 'Gate',
            'ipAddress': '10.10.10.10',
            'status': 'Maintenance',
        }, format='json')
        self.assertEqual(res.status_code, 200)

    def test_allows_multiple_blank_ips_on_switches(self):
        res1 = self.client.post('/cctv/api/cameras/switches/', {
            'name': 'Switch A',
            'location': 'Block A',
            'ipAddress': '',
        }, format='json')
        res2 = self.client.post('/cctv/api/cameras/switches/', {
            'name': 'Switch B',
            'location': 'Block B',
            'ipAddress': '',
        }, format='json')
        self.assertEqual(res1.status_code, 201)
        self.assertEqual(res2.status_code, 201)

    def test_bulk_create_rejects_intra_batch_duplicate_ips(self):
        res = self.client.post('/cctv/api/cameras/bulk_create/', [
            {'cameraId': 'CAM-B1', 'name': 'B1', 'siteName': 'A', 'ipAddress': '10.10.10.50'},
            {'cameraId': 'CAM-B2', 'name': 'B2', 'siteName': 'A', 'ipAddress': '10.10.10.50'},
        ], format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Camera.objects.filter(ipAddress='10.10.10.50').count(), 0)

    def test_upload_excel_csv_rejects_duplicate_and_rolls_back(self):
        csv_content = (
            "Name,IP Address,Block,Floor\n"
            "Cam Unique,10.10.10.99,A BLOCK,1\n"
            "Cam Dup,10.10.10.10,A BLOCK,2\n"
        ).encode('utf-8')
        upload = SimpleUploadedFile('cameras.csv', csv_content, content_type='text/csv')
        res = self.client.post('/cctv/api/cameras/upload_excel/', {'file': upload})
        self.assertEqual(res.status_code, 400)
        self.assertIn('Duplicate IP Protocol', res.data.get('message', ''))
        self.assertFalse(Camera.objects.filter(ipAddress='10.10.10.99').exists())

    def test_check_ip_endpoint(self):
        res = self.client.get('/cctv/api/cameras/check-ip/', {'ip': '10.10.10.10'})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data['exists'])
        self.assertEqual(res.data['owner']['type'], 'Camera')
        self.assertEqual(res.data['owner']['id'], self.cam.id)

        res_self = self.client.get('/cctv/api/cameras/check-ip/', {
            'ip': '10.10.10.10',
            'exclude_type': 'camera',
            'exclude_id': self.cam.id,
        })
        self.assertEqual(res_self.status_code, 200)
        self.assertFalse(res_self.data['exists'])

        res_free = self.client.get('/cctv/api/cameras/check-ip/', {'ip': '10.10.10.250'})
        self.assertEqual(res_free.status_code, 200)
        self.assertFalse(res_free.data['exists'])
