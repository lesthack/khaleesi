# -*- coding: utf-8 -*-
from django.contrib.auth.models import User, Permission
from django.test import TestCase
from track.models import proyecto, modulo, tarea, pizarron


class BoardAbandonarTest(TestCase):

    def setUp(self):
        self.jefe = User.objects.create_user('jefe', password='x', is_staff=True)
        self.dev = User.objects.create_user('dev', password='x', is_staff=True)
        self.dev.user_permissions.add(Permission.objects.get(codename='change_tarea'))
        view_proyecto = proyecto.objects.create(proyecto='P', created_by=self.jefe)
        view_modulo = modulo.objects.create(proyecto=view_proyecto, modulo='M', created_by=self.jefe)
        # Asignada por jefe a dev: el pizarron inicial queda como Asignado (0)
        self.tarea = tarea.objects.create(modulo=view_modulo, nombre='T', descripcion='D', responsable=self.dev, created_by=self.jefe)
        self.client.force_login(self.dev)

    def marcar(self, status):
        pizarron(tarea=self.tarea, status=status, created_by=self.dev).save()

    def board(self, status):
        return self.client.get('/admin/track/tarea/{0}/change/board/{1}/'.format(self.tarea.id, status))

    def test_abandonar_tarea_en_proceso(self):
        self.marcar(1)
        self.marcar(2)
        response = self.board(7)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.tarea.get_last_status_number(), 7)
        self.assertEqual(tarea.objects.get(id=self.tarea.id).status, 1)

    def test_no_abandonar_tarea_asignada(self):
        response = self.board(7)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.tarea.get_last_status_number(), 0)

    def test_no_abandonar_tarea_terminada(self):
        self.marcar(1)
        self.marcar(2)
        self.marcar(4)
        response = self.board(7)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.tarea.get_last_status_number(), 4)

    def test_no_reasignar_desde_board(self):
        self.marcar(1)
        response = self.board(6)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.tarea.get_last_status_number(), 1)

    def test_solo_responsable_abandona(self):
        self.marcar(1)
        self.client.force_login(self.jefe)
        response = self.board(7)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.tarea.get_last_status_number(), 1)

    def test_boton_abandonar(self):
        url = '/admin/track/tarea/{0}/change/'.format(self.tarea.id)
        self.assertNotContains(self.client.get(url), './board/7/')
        self.marcar(1)
        self.assertContains(self.client.get(url), './board/7/')
        self.marcar(2)
        self.marcar(4)
        self.assertNotContains(self.client.get(url), './board/7/')
